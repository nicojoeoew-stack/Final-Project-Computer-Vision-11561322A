"""
GestureSense - Real-time hand gesture recognition using classical OpenCV.

The program segments the hand with a YCrCb + HSV skin-colour model,
cleans the mask with morphology, finds the largest hand contour, and
estimates the number of extended fingers from the radial distance profile
of the contour plus convexity defects.  The finger count is mapped to one
of six static gestures: Fist, Point, Peace, Three, Four and Open Palm.

Usage
-----
    python final.py                          # live webcam (default camera 0)
    python final.py --video demo/clip.mov    # process a recorded video
    python final.py --image hand.jpg         # process one image
    python final.py --record out.mp4         # save the annotated dashboard
    python final.py --video clip.mov --record out.mp4 --no-window

Controls
--------
    q / Esc : quit
    m       : mirror the camera image
    d       : cycle camera / mask / contour views
    s       : save a PNG snapshot of the dashboard
    r       : start / stop recording
    space   : pause or resume video playback

Author: Nicholas Joe Sumantri (Student ID 11561322A)
Course: Computer Vision - Final Project, I-Shou University
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Optional

import cv2
import numpy as np

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

WINDOW = "GestureSense - Classical OpenCV Hand Gesture Recognition"
DASH_W, DASH_H = 1280, 720          # dashboard / recording resolution
HEADER_H, FOOTER_H = 64, 40
CAM_W, CAM_H = 800, 600             # left camera panel (exact 4:3)
INFO_W = 424                        # right information panel
PROC_W = 960                        # processing width (height follows 4:3)

GESTURES = {
    0: "FIST",
    1: "POINT",
    2: "PEACE",
    3: "THREE",
    4: "FOUR",
    5: "OPEN PALM",
}
GUIDED_SEQUENCE = [0, 1, 2, 3, 4, 5]  # order used by --guided and the recorder

# BGR colours used by the dashboard
BG        = (26, 23, 21)
PANEL     = (43, 38, 34)
PANEL_2   = (55, 49, 43)
WHITE     = (245, 245, 245)
GRAY      = (155, 155, 155)
DARK_GRAY = (95, 95, 95)
CYAN      = (255, 215, 0)
GREEN     = (80, 225, 90)
RED       = (70, 70, 235)
YELLOW    = (0, 215, 255)
MAGENTA   = (230, 80, 230)
ORANGE    = (0, 150, 255)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def clamp(value: int, low: int, high: int) -> int:
    """Return *value* limited to the inclusive range [low, high]."""
    return max(low, min(high, int(value)))


def center_crop_4_3(frame: np.ndarray) -> np.ndarray:
    """Crop a 16:9 (or any) frame to the largest centred 4:3 region."""
    h, w = frame.shape[:2]
    target_w = min(w, int(round(h * 4 / 3)))
    x0 = (w - target_w) // 2
    return frame[:, x0:x0 + target_w]


def default_roi(w: int, h: int) -> tuple[int, int, int, int]:
    """Return the active region (x1, y1, x2, y2) where the hand is expected.

    The guided recording puts the hand in the centre-right part of the 4:3
    crop (the helper's preview is mirrored).  The face sits further right
    and is mostly outside the region, so it cannot dominate the skin mask.
    Restricting the search area is the single most effective classical
    defence against other skin-coloured objects in the room.
    """
    return (int(0.40 * w), int(0.25 * h), int(0.90 * w), int(0.99 * h))


def put_text(img, text, org, scale=0.7, color=WHITE, thickness=2,
             font=cv2.FONT_HERSHEY_SIMPLEX, align_right=False):
    """Draw text, optionally right-aligned at *org*."""
    if align_right:
        (tw, _), _ = cv2.getTextSize(text, font, scale, thickness)
        org = (org[0] - tw, org[1])
    cv2.putText(img, text, org, font, scale, color, thickness, cv2.LINE_AA)


def draw_round_rect(img, x1, y1, x2, y2, color, thickness=2, radius=16):
    """Draw a rectangle with rounded corners (OpenCV has no such primitive)."""
    cv2.line(img, (x1 + radius, y1), (x2 - radius, y1), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x1 + radius, y2), (x2 - radius, y2), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x1, y1 + radius), (x1, y2 - radius), color, thickness, cv2.LINE_AA)
    cv2.line(img, (x2, y1 + radius), (x2, y2 - radius), color, thickness, cv2.LINE_AA)
    cv2.ellipse(img, (x1 + radius, y1 + radius), (radius, radius), 180, 0, 90,
                color, thickness, cv2.LINE_AA)
    cv2.ellipse(img, (x2 - radius, y1 + radius), (radius, radius), 270, 0, 90,
                color, thickness, cv2.LINE_AA)
    cv2.ellipse(img, (x2 - radius, y2 - radius), (radius, radius), 0, 0, 90,
                color, thickness, cv2.LINE_AA)
    cv2.ellipse(img, (x1 + radius, y2 - radius), (radius, radius), 90, 0, 90,
                color, thickness, cv2.LINE_AA)


def fill_round_rect(img, x1, y1, x2, y2, color, radius=16):
    """Filled rounded rectangle used for cards and badges."""
    cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), color, -1)
    cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), color, -1)
    for cx, cy, a0, a1 in ((x1 + radius, y1 + radius, 180, 270),
                           (x2 - radius, y1 + radius, 270, 360),
                           (x2 - radius, y2 - radius, 0, 90),
                           (x1 + radius, y2 - radius, 90, 180)):
        cv2.ellipse(img, (cx, cy), (radius, radius), 0, a0, a1, color, -1, cv2.LINE_AA)


def load_timeline(path: Optional[str]):
    """Load a recorder timeline: [{'label': 'FIST', 'start': 4.0, 'end': 12.0}, ...]."""
    if not path:
        return []
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        return data.get("segments", [])
    return data


def expected_gesture(segments, t: float) -> str:
    for seg in segments:
        if seg["start"] <= t < seg["end"]:
            return seg["label"]
    return ""


# ---------------------------------------------------------------------------
# Hand analysis
# ---------------------------------------------------------------------------

@dataclass
class HandResult:
    found: bool = False
    count: int = 0
    confidence: float = 0.0
    mask: Optional[np.ndarray] = None
    contour: Optional[np.ndarray] = None
    hull: Optional[np.ndarray] = None
    defects: list = field(default_factory=list)
    palm_center: Optional[tuple] = None
    palm_radius: float = 0.0
    fingertips: list = field(default_factory=list)
    solidity: float = 0.0


def skin_mask(frame: np.ndarray) -> np.ndarray:
    """Return a binary skin mask using combined YCrCb and HSV thresholds.

    YCrCb gives a stable chrominance description of skin, while HSV
    saturation rejects neutral objects such as white walls or paper.
    """
    blurred = cv2.GaussianBlur(frame, (5, 5), 0)

    ycrcb = cv2.cvtColor(blurred, cv2.COLOR_BGR2YCrCb)
    # Chrominance bounds were measured on the demo webcam: skin has a high
    # Cr value (warm red component) and moderate Cb.  Beige walls and wooden
    # furniture fall just below the Cr lower bound.
    mask_ycrcb = cv2.inRange(ycrcb, (0, 136, 103), (255, 170, 126))

    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
    mask_hsv1 = cv2.inRange(hsv, (0, 40, 30), (25, 255, 255))
    mask_hsv2 = cv2.inRange(hsv, (160, 40, 30), (180, 255, 255))
    mask_hsv = cv2.bitwise_or(mask_hsv1, mask_hsv2)

    mask = cv2.bitwise_and(mask_ycrcb, mask_hsv)

    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k3, iterations=1)
    # A light close removes speckle without bridging the gaps between
    # adjacent fingers, which would merge several fingertips into one.
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k5, iterations=1)
    mask = cv2.GaussianBlur(mask, (5, 5), 0)
    _, mask = cv2.threshold(mask, 100, 255, cv2.THRESH_BINARY)
    return mask


def _valid_defects(contour, hull_idx, palm_center, palm_radius):
    """Filter convexity defects that look like valleys between fingers."""
    if hull_idx is None or len(contour) < 3:
        return []
    defects = cv2.convexityDefects(contour, hull_idx)
    if defects is None:
        return []
    defects = defects.reshape(-1, 4)

    valid = []
    for i in range(defects.shape[0]):
        s, e, f, d = defects[i]
        start = tuple(int(v) for v in contour[s][0])
        end = tuple(int(v) for v in contour[e][0])
        far = tuple(int(v) for v in contour[f][0])
        depth = d / 256.0

        # A valley between two extended fingers is deep and narrow.  The
        # palm border produces shallow or wide defects, so these two
        # measurements already separate finger gaps from other concavities.
        if depth < max(15.0, 0.20 * palm_radius):
            continue

        a = np.array(start, dtype=np.float32) - np.array(far, dtype=np.float32)
        b = np.array(end, dtype=np.float32) - np.array(far, dtype=np.float32)
        denom = (np.linalg.norm(a) * np.linalg.norm(b)) + 1e-6
        angle = np.degrees(np.arccos(np.clip(np.dot(a, b) / denom, -1.0, 1.0)))
        if angle > 100.0:
            continue

        valid.append({
            "start": start, "end": end, "far": far,
            "depth": float(depth), "angle": float(angle),
        })
    return valid


def _radial_peaks(contour, center, palm_radius, n_samples=600):
    """Find fingertip candidates as radial peaks along the contour.

    The contour is resampled by arc length (not by angle).  Angular
    resampling merges neighbouring fingertips whenever they are only a few
    degrees apart, which happens often when the fingers are held close
    together.  Arc-length sampling keeps the outline order and therefore
    keeps those fingers separate.  A peak is accepted when it reaches well
    beyond the palm and rises clearly above the valleys around it.
    """
    pts = contour.reshape(-1, 2).astype(np.float32)
    if len(pts) < 8:
        return [], np.zeros(n_samples, dtype=np.float32)

    step = np.linalg.norm(np.diff(np.vstack([pts, pts[:1]]), axis=0), axis=1)
    arc = np.r_[0.0, np.cumsum(step)]
    perimeter = arc[-1]
    if perimeter < 50:
        return [], np.zeros(n_samples, dtype=np.float32)

    sample = np.linspace(0.0, perimeter, n_samples, endpoint=False)
    xs = np.interp(sample, arc, np.r_[pts[:, 0], pts[0, 0]])
    ys = np.interp(sample, arc, np.r_[pts[:, 1], pts[0, 1]])
    radius = np.hypot(xs - center[0], ys - center[1])
    angle = np.degrees(np.arctan2(ys - center[1], xs - center[0]))

    # Light circular smoothing suppresses pixel noise while keeping the
    # small dips between adjacent fingertips.
    k = 5
    padded = np.r_[radius[-k:], radius, radius[:k]]
    smooth = np.convolve(padded, np.ones(k) / k, mode="same")[k:-k]

    # The wrist points at the lowest contour pixel.  Everything within a
    # 55-degree sector around that direction is the forearm, not a finger.
    wrist = pts[int(np.argmax(pts[:, 1]))]
    wrist_angle = np.degrees(np.arctan2(wrist[1] - center[1],
                                       wrist[0] - center[0]))

    # A real fingertip reaches clearly beyond the palm.  A fist stays below
    # ~1.4 x palm radius, which makes this threshold an effective fist gate.
    threshold = 1.45 * palm_radius
    min_sep = n_samples // 14
    window = max(8, n_samples // 20)
    candidates = []

    for i in range(n_samples):
        if smooth[i] < threshold:
            continue
        if not (smooth[i] >= smooth[(i - 1) % n_samples] and
                smooth[i] > smooth[(i + 1) % n_samples]):
            continue
        # Extended fingertips reach well above the palm centre.  A folded
        # thumb or a knuckle stays close to the palm height, so this rule
        # also rejects the fist and the bottom corners of the ROI.
        if ys[i] > center[1] - 1.20 * palm_radius:
            continue
        if abs((angle[i] - wrist_angle + 180.0) % 360.0 - 180.0) < 55.0:
            continue
        # Prominence relative to the deepest valley in a local window.
        valley = min(smooth[(i + j) % n_samples]
                     for j in range(-window, window + 1))
        if smooth[i] - valley < max(6.0, 0.08 * palm_radius):
            continue
        candidates.append((i, float(smooth[i])))

    # Keep the strongest peak in any group of closely spaced candidates.
    candidates.sort(key=lambda t: t[1], reverse=True)
    peaks = []
    for cand in candidates:
        if all(min(abs(cand[0] - p[0]), n_samples - abs(cand[0] - p[0])) >= min_sep
               for p in peaks):
            peaks.append(cand)
    peaks.sort(key=lambda t: t[0])

    # The two sides of one broad fingertip can still produce two peaks.
    # Merge peaks whose Euclidean distance is small compared with the palm.
    tips = []
    for i, _ in sorted(peaks, key=lambda p: p[1], reverse=True):
        point = (int(round(xs[i])), int(round(ys[i])))
        if all(np.hypot(point[0] - q[0], point[1] - q[1]) >= 0.35 * palm_radius
               for q in tips):
            tips.append(point)
    tips.sort(key=lambda p: p[0])
    return tips, smooth


def analyze_hand(frame: np.ndarray, roi, draw_frame: Optional[np.ndarray] = None) -> HandResult:
    """Run the full classical pipeline on one BGR frame.

    Parameters
    ----------
    frame : BGR image at processing resolution.
    roi   : (x1, y1, x2, y2) active hand region.
    draw_frame : optional BGR image on which to draw the analysis overlay.

    Returns
    -------
    HandResult with the mask, contour, hull, defects, palm, fingertips and count.
    """
    result = HandResult()
    mask = skin_mask(frame)
    x1, y1, x2, y2 = roi

    roi_mask = np.zeros_like(mask)
    roi_mask[y1:y2, x1:x2] = 255
    mask = cv2.bitwise_and(mask, roi_mask)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        result.mask = mask
        return result

    min_area = 0.018 * (x2 - x1) * (y2 - y1)
    candidates = [c for c in contours if cv2.contourArea(c) > min_area]
    if not candidates:
        result.mask = mask
        return result

    contour = max(candidates, key=cv2.contourArea)
    area = cv2.contourArea(contour)
    hull_points = cv2.convexHull(contour, returnPoints=True)
    hull_area = cv2.contourArea(hull_points) + 1e-6
    solidity = area / hull_area

    if area < min_area or solidity < 0.25:
        result.mask = mask
        return result

    hand_mask = np.zeros_like(mask)
    cv2.drawContours(hand_mask, [contour], -1, 255, -1)
    dist = cv2.distanceTransform(hand_mask, cv2.DIST_L2, 5)
    _, palm_radius, _, palm_loc = cv2.minMaxLoc(dist)
    if palm_radius < 12:
        result.mask = mask
        return result
    palm_center = (int(palm_loc[0]), int(palm_loc[1]))

    hull_idx = cv2.convexHull(contour, returnPoints=False)
    defects = _valid_defects(contour, hull_idx, palm_center, palm_radius)
    tips, profile = _radial_peaks(contour, palm_center, palm_radius)

    # Combine two classical cues.  Extended fingertips give the small
    # counts (0/1/2), where a single valley between two fingers is not
    # reliable.  From three fingers upwards every additional finger opens
    # one more deep, narrow convexity defect, so defects + 1 is exact even
    # when adjacent fingertips are close together.  A fist shows no
    # fingertip peak at all and is therefore counted as zero.
    if not tips:
        count = 0
    elif len(defects) <= 1:
        count = len(tips)
    else:
        count = len(defects) + 1
    count = clamp(count, 0, 5)

    result.found = True
    result.count = count
    result.mask = mask
    result.contour = contour
    result.hull = hull_points
    result.defects = defects
    result.palm_center = palm_center
    result.palm_radius = float(palm_radius)
    result.fingertips = tips
    result.solidity = float(solidity)

    if draw_frame is not None:
        cv2.drawContours(draw_frame, [contour], -1, GREEN, 2, cv2.LINE_AA)
        cv2.drawContours(draw_frame, [hull_points], -1, CYAN, 2, cv2.LINE_AA)
        for d in defects:
            cv2.line(draw_frame, d["start"], d["far"], RED, 1, cv2.LINE_AA)
            cv2.line(draw_frame, d["end"], d["far"], RED, 1, cv2.LINE_AA)
            cv2.circle(draw_frame, d["far"], 4, RED, -1, cv2.LINE_AA)
        cx, cy = palm_center
        cv2.circle(draw_frame, palm_center, int(palm_radius), YELLOW, 1, cv2.LINE_AA)
        cv2.circle(draw_frame, palm_center, 4, YELLOW, -1, cv2.LINE_AA)
        for tip in tips:
            cv2.circle(draw_frame, tip, 7, MAGENTA, 2, cv2.LINE_AA)

    return result


# ---------------------------------------------------------------------------
# Temporal smoothing
# ---------------------------------------------------------------------------

class GestureSmoother:
    """Majority vote over the last few frames to suppress flicker."""

    def __init__(self, size: int = 21):
        self.history = deque(maxlen=size)
        self.count = 0
        self.confidence = 0.0

    def update(self, result: HandResult):
        if not result.found:
            if self.history:
                self.history.popleft()
            if len(self.history) == 0:
                self.count = 0
                self.confidence = 0.0
            return self.count, self.confidence

        self.history.append(result.count)
        votes = Counter(self.history)
        self.count, votes_n = votes.most_common(1)[0]
        self.confidence = votes_n / len(self.history)
        return self.count, self.confidence

    def reset(self):
        self.history.clear()
        self.count = 0
        self.confidence = 0.0


# ---------------------------------------------------------------------------
# Dashboard rendering
# ---------------------------------------------------------------------------

def fit_panel(image: np.ndarray, width: int, height: int) -> np.ndarray:
    """Resize with letterboxing, preserving aspect ratio."""
    h, w = image.shape[:2]
    scale = min(width / w, height / h)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_LINEAR)
    panel = np.full((height, width, 3), PANEL, np.uint8)
    x, y = (width - nw) // 2, (height - nh) // 2
    panel[y:y + nh, x:x + nw] = resized
    return panel


def draw_roi(frame: np.ndarray, roi):
    x1, y1, x2, y2 = roi
    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), (30, 30, 30), -1)
    cv2.addWeighted(overlay, 0.12, frame, 0.88, 0, frame)
    # Corner brackets in accent colour.
    L = 34
    for (px, py, sx, sy) in ((x1, y1, 1, 1), (x2, y1, -1, 1),
                             (x2, y2, -1, -1), (x1, y2, 1, -1)):
        cv2.line(frame, (px, py), (px + sx * L, py), CYAN, 3, cv2.LINE_AA)
        cv2.line(frame, (px, py), (px, py + sy * L), CYAN, 3, cv2.LINE_AA)
    put_text(frame, "PLACE HAND INSIDE", (x1 + 12, y1 + 28), 0.62, CYAN, 2)


def render_dashboard(frame: np.ndarray, result: HandResult, count: int,
                     confidence: float, fps: float, mode: str, mirrored: bool,
                     recording: bool, elapsed: float, expected: str = "",
                     paused: bool = False, view: int = 0,
                     roi=None) -> np.ndarray:
    """Compose the 1280x720 dashboard shown on screen and written to video."""
    dash = np.full((DASH_H, DASH_W, 3), BG, np.uint8)

    # Header ---------------------------------------------------------------
    cv2.rectangle(dash, (0, 0), (DASH_W, HEADER_H), PANEL, -1)
    cv2.rectangle(dash, (0, HEADER_H - 3), (DASH_W, HEADER_H), CYAN, -1)
    put_text(dash, "GESTURESENSE", (28, 42), 0.95, CYAN, 2)
    put_text(dash, "classical OpenCV hand gesture recognition", (250, 40),
             0.52, GRAY, 1)
    if recording:
        cv2.circle(dash, (DASH_W - 330, 32), 8, RED, -1)
        put_text(dash, "REC", (DASH_W - 315, 40), 0.55, RED, 2)
    put_text(dash, f"{fps:4.1f} FPS", (DASH_W - 185, 40), 0.6, WHITE, 2)
    put_text(dash, f"{elapsed:05.1f}s", (DASH_W - 70, 40), 0.6, GRAY, 1)

    # Camera panel --------------------------------------------------------
    cam_x, cam_y = 24, HEADER_H + 12
    cam = frame.copy()
    if roi is None:
        roi = default_roi(cam.shape[1], cam.shape[0])
    draw_roi(cam, roi)

    # Analysis overlays are drawn on the camera image by analyze_hand().
    if view == 1:
        vis = cv2.cvtColor(result.mask if result.mask is not None else
                           np.zeros(cam.shape[:2], np.uint8), cv2.COLOR_GRAY2BGR)
        if result.contour is not None:
            cv2.drawContours(vis, [result.contour], -1, GREEN, 2, cv2.LINE_AA)
            cv2.drawContours(vis, [result.hull], -1, CYAN, 2, cv2.LINE_AA)
    elif view == 2:
        vis = cv2.cvtColor(result.mask if result.mask is not None else
                           np.zeros(cam.shape[:2], np.uint8), cv2.COLOR_GRAY2BGR)
        vis = cv2.cvtColor(vis, cv2.COLOR_BGR2GRAY)
        vis = cv2.applyColorMap(vis, cv2.COLORMAP_TURBO)
    else:
        vis = cam

    if mirrored:
        vis = cv2.flip(vis, 1)
    cam_panel = fit_panel(vis, CAM_W, CAM_H)
    dash[cam_y:cam_y + CAM_H, cam_x:cam_x + CAM_W] = cam_panel
    cv2.rectangle(dash, (cam_x, cam_y), (cam_x + CAM_W, cam_y + CAM_H), PANEL_2, 2)

    # Label strip over the camera panel
    if paused:
        put_text(dash, "PAUSED", (cam_x + CAM_W - 120, cam_y + 34), 0.8, YELLOW, 2)

    # Information panel ---------------------------------------------------
    ix = cam_x + CAM_W + 20
    iy = cam_y
    iw = INFO_W
    ih = CAM_H

    # Gesture card
    fill_round_rect(dash, ix, iy, ix + iw, iy + 230, PANEL, 18)
    put_text(dash, "DETECTED GESTURE", (ix + 22, iy + 34), 0.52, GRAY, 1)
    if result.found:
        gesture = GESTURES.get(count, "UNKNOWN")
        color = GREEN if count == GESTURES_INDEX.get(expected, count) or not expected else YELLOW
        put_text(dash, gesture, (ix + 22, iy + 105), 1.35, color, 3)
        put_text(dash, f"{count}", (ix + iw - 118, iy + 118), 3.4, CYAN, 6)
        put_text(dash, "FINGERS", (ix + iw - 118, iy + 150), 0.45, GRAY, 1)
    else:
        put_text(dash, "NO HAND", (ix + 22, iy + 105), 1.25, RED, 3)
        put_text(dash, "show your hand", (ix + 22, iy + 140), 0.55, GRAY, 1)

    # Confidence bar
    bar_x, bar_y, bar_w, bar_h = ix + 22, iy + 180, iw - 44, 12
    cv2.rectangle(dash, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), PANEL_2, -1)
    fill = int(bar_w * (confidence if result.found else 0.0))
    if fill > 0:
        cv2.rectangle(dash, (bar_x, bar_y), (bar_x + fill, bar_y + bar_h),
                      GREEN if confidence > 0.75 else YELLOW, -1)
    put_text(dash, f"confidence {confidence * 100:3.0f}%", (bar_x, bar_y + 34),
             0.45, GRAY, 1)

    # Expected prompt
    py = iy + 252
    fill_round_rect(dash, ix, py, ix + iw, py + 72, PANEL, 14)
    put_text(dash, "EXPECTED" if expected else "NEXT GESTURE", (ix + 20, py + 26),
             0.45, GRAY, 1)
    prompt = expected if expected else "free practice"
    put_text(dash, prompt, (ix + 20, py + 58), 0.85, YELLOW if expected else CYAN, 2)

    # Segmentation thumbnail
    ty = py + 92
    fill_round_rect(dash, ix, ty, ix + iw, ty + 194, PANEL, 14)
    put_text(dash, "SEGMENTATION", (ix + 20, ty + 28), 0.45, GRAY, 1)
    if result.mask is not None:
        mh, mw = result.mask.shape[:2]
        rx1, ry1, rx2, ry2 = default_roi(mw, mh)
        thumb = cv2.cvtColor(result.mask[ry1:ry2, rx1:rx2], cv2.COLOR_GRAY2BGR)
        if result.contour is not None:
            shifted = result.contour - np.array([[rx1, ry1]], dtype=np.int32)
            cv2.drawContours(thumb, [shifted], -1, GREEN, 1, cv2.LINE_AA)
        thumb = fit_panel(thumb, iw - 40, 130)
        dash[ty + 40:ty + 170, ix + 20:ix + iw - 20] = thumb
    put_text(dash, f"palm r={result.palm_radius:.0f}px  solidity={result.solidity:.2f}",
             (ix + 20, ty + 188), 0.42, DARK_GRAY, 1)

    # Footer --------------------------------------------------------------
    cv2.rectangle(dash, (0, DASH_H - FOOTER_H), (DASH_W, DASH_H), PANEL, -1)
    keys = "m mirror   d view   s snapshot   r record   space pause   q quit"
    put_text(dash, keys, (24, DASH_H - 14), 0.48, GRAY, 1)
    put_text(dash, "Nicholas Joe Sumantri  |  11561322A", (DASH_W - 24, DASH_H - 14),
             0.48, DARK_GRAY, 1, align_right=True)

    return dash


# Map expected label text back to its index for colour comparison.
GESTURES_INDEX = {name: idx for idx, name in GESTURES.items()}


# ---------------------------------------------------------------------------
# I/O and main loop
# ---------------------------------------------------------------------------

def open_source(args):
    if args.image:
        frame = cv2.imread(args.image)
        if frame is None:
            raise SystemExit(f"Cannot read image: {args.image}")
        return "image", None, frame
    if args.video:
        cap = cv2.VideoCapture(args.video)
        if not cap.isOpened():
            raise SystemExit(f"Cannot open video: {args.video}")
        return "video", cap, None
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit(
            "Cannot open the camera. On macOS, allow camera access for the\n"
            "terminal/Python in System Settings > Privacy & Security > Camera.\n"
            "You can also use --video FILE or --image FILE."
        )
    return "camera", cap, None


def save_snapshot(dash: np.ndarray):
    os.makedirs("snapshots", exist_ok=True)
    path = os.path.join("snapshots", f"gesture_{time.strftime('%Y%m%d_%H%M%S')}.png")
    cv2.imwrite(path, dash)
    print("Saved", path)


def parse_roi(text: str, w: int, h: int) -> tuple[int, int, int, int]:
    """Convert ``x1,y1,x2,y2`` fractions into pixel coordinates."""
    try:
        x1, y1, x2, y2 = (float(v) for v in text.split(","))
    except ValueError:
        raise SystemExit("--roi expects four fractions: x1,y1,x2,y2")
    return (int(x1 * w), int(y1 * h), int(x2 * w), int(y2 * h))


def main():
    parser = argparse.ArgumentParser(description="GestureSense - classical OpenCV hand gestures")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--camera", type=int, default=0, help="webcam index (default 0)")
    src.add_argument("--video", help="path to a recorded video")
    src.add_argument("--image", help="path to a single image")
    parser.add_argument("--record", help="write the annotated dashboard to this MP4")
    parser.add_argument("--no-window", action="store_true", help="headless processing")
    parser.add_argument("--duration", type=float, default=None, help="stop after N seconds")
    parser.add_argument("--log", help="write per-frame CSV predictions")
    parser.add_argument("--timeline", help="recorder timeline JSON for expected gestures")
    parser.add_argument("--guided", action="store_true",
                        help="show the six-gesture prompt sequence")
    parser.add_argument("--segment-seconds", type=float, default=8.0,
                        help="seconds per gesture in --guided mode")
    parser.add_argument("--proc-width", type=int, default=PROC_W,
                        help="processing width (default 960)")
    parser.add_argument("--roi", default=None,
                        help="hand region as x1,y1,x2,y2 fractions of the frame")
    args = parser.parse_args()

    kind, cap, still = open_source(args)
    if kind == "image":
        assert still is not None
        frame = center_crop_4_3(still)
        scale = args.proc_width / frame.shape[1]
        frame = cv2.resize(frame, (args.proc_width, int(frame.shape[0] * scale)),
                           interpolation=cv2.INTER_AREA)
        roi = default_roi(frame.shape[1], frame.shape[0])
        if args.roi:
            roi = parse_roi(args.roi, frame.shape[1], frame.shape[0])
        result = analyze_hand(frame, roi, frame)
        dash = render_dashboard(frame, result, result.count, 1.0, 0.0, "image", False,
                                False, 0.0, roi=roi)
        if args.record:
            cv2.imwrite(args.record, dash)
        if not args.no_window:
            cv2.imshow(WINDOW, dash)
            cv2.waitKey(0)
        return

    fps_src = cap.get(cv2.CAP_PROP_FPS) if kind == "video" else 30.0
    fps_src = fps_src if fps_src and 1 < fps_src < 121 else 30.0
    writer = None
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(args.record, fourcc, fps_src, (DASH_W, DASH_H))
        if not writer.isOpened():
            raise SystemExit(f"Cannot create video: {args.record}")

    segments = load_timeline(args.timeline)
    log_rows = []
    smoother = GestureSmoother()
    mirrored = kind == "camera"
    view = 0
    paused = False
    recording = writer is not None
    started = time.perf_counter()
    frame_idx = 0
    fps_display = 0.0

    print("GestureSense running. Keys: m mirror, d view, s snapshot, "
          "r record, space pause, q quit.")
    while True:
        loop_start = time.perf_counter()
        if kind == "camera":
            ok, raw = cap.read()
            if not ok:
                print("Camera stopped sending frames.")
                break
            if mirrored:
                raw = cv2.flip(raw, 1)
        else:
            if paused:
                key = cv2.waitKey(30) & 0xFF if not args.no_window else 0xFF
                if key == ord(" "):
                    paused = False
                elif key in (ord("q"), 27):
                    break
                continue
            ok, raw = cap.read()
            if not ok:
                break

        if kind == "video":
            elapsed = frame_idx / fps_src
        else:
            elapsed = time.perf_counter() - started
        if args.duration is not None and elapsed > args.duration:
            break

        crop = center_crop_4_3(raw)
        scale = args.proc_width / crop.shape[1]
        proc = cv2.resize(crop, (args.proc_width, max(2, int(crop.shape[0] * scale))),
                          interpolation=cv2.INTER_AREA)

        roi = default_roi(proc.shape[1], proc.shape[0])
        if args.roi:
            roi = parse_roi(args.roi, proc.shape[1], proc.shape[0])
        result = analyze_hand(proc, roi, proc)
        count, confidence = smoother.update(result)

        expected = ""
        if segments:
            expected = expected_gesture(segments, elapsed)
        elif args.guided:
            idx = int(elapsed // args.segment_seconds)
            if 0 <= idx < len(GUIDED_SEQUENCE):
                expected = GESTURES[GUIDED_SEQUENCE[idx]]

        # FPS with exponential smoothing.  A file is processed as fast as
        # possible, so showing the measured speed would be misleading;
        # report the source frame rate instead.
        if kind == "video":
            fps_display = fps_src
        else:
            inst_fps = 1.0 / max(1e-6, time.perf_counter() - loop_start)
            fps_display = inst_fps if fps_display == 0 else 0.9 * fps_display + 0.1 * inst_fps

        dash = render_dashboard(proc, result, count, confidence, fps_display,
                                kind, mirrored, recording, elapsed, expected,
                                paused, view, roi)

        if writer is not None:
            writer.write(dash)

        if args.log:
            log_rows.append([
                frame_idx, f"{elapsed:.3f}", expected,
                GESTURES.get(count, "NONE") if result.found else "NO_HAND",
                count, f"{confidence:.3f}", int(result.found),
                f"{fps_display:.2f}", int(result.palm_radius),
            ])

        if not args.no_window:
            cv2.imshow(WINDOW, dash)
            key = cv2.waitKey(1 if kind == "camera" else max(1, int(1000 / fps_src))) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("m"):
                mirrored = not mirrored
            if key == ord("d"):
                view = (view + 1) % 3
            if key == ord("s"):
                save_snapshot(dash)
            if key == ord("r"):
                if writer is None:
                    out = os.path.join("scans", f"gesture_{time.strftime('%Y%m%d_%H%M%S')}.mp4")
                    os.makedirs("scans", exist_ok=True)
                    writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"),
                                             fps_src, (DASH_W, DASH_H))
                    print("Recording to", out)
                    recording = True
                else:
                    writer.release()
                    writer = None
                    recording = False
                    print("Recording stopped.")
            if key == ord(" "):
                paused = not paused
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break

        frame_idx += 1

    if writer is not None:
        writer.release()
    if cap is not None:
        cap.release()
    cv2.destroyAllWindows()

    if args.log and log_rows:
        os.makedirs(os.path.dirname(os.path.abspath(args.log)), exist_ok=True)
        with open(args.log, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["frame", "time", "expected", "predicted", "fingers",
                        "confidence", "found", "fps", "palm_radius"])
            w.writerows(log_rows)
        print("Wrote", args.log)


if __name__ == "__main__":
    main()
