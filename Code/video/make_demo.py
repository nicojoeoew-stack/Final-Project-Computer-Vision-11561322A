"""Build the live-demo montage for the GestureSense video.

Six 6.5-second clips from demo/live_demo_annotated.mp4 are placed on a
1920x1080 dark canvas with a title, caption, and six progress chips.
The clips are joined with an intro and an outro card.
"""

import json
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
os.environ["PATH"] = str(ROOT / "tools" / "manim-env" / "bin") + os.pathsep + os.environ.get("PATH", "")
VIDEO = ROOT / "demo" / "live_demo8_annotated.mp4"
TIMELINE = ROOT / "demo" / "live_webcam8.json"
ASSETS = ROOT / "video" / "assets"
CLIPS = ROOT / "video" / "demo_clips"
W, H = 1920, 1080
BG = "#0A1220"
CYAN = "#38BDF8"
GOLD = "#F5C542"
GREEN = "#34D399"
INK = "#E5EDF7"
MUTED = "#94A3B8"
PANEL = "#111C2E"

FONT_PATH = "/System/Library/Fonts/HelveticaNeue.ttc"
F_REG = ImageFont.truetype(FONT_PATH, 1, index=0)
F_BOLD = ImageFont.truetype(FONT_PATH, 1, index=1)


def font(size, bold=False, index=None):
    if index is not None:
        return ImageFont.truetype(FONT_PATH, size, index=index)
    return ImageFont.truetype(FONT_PATH, size, index=1 if bold else 0)


def text(draw, xy, s, size, color, bold=False, anchor="mm", index=None):
    draw.text(xy, s, font=font(size, bold, index), fill=color, anchor=anchor)


def chips(draw, active):
    labels = ["FIST", "POINT", "PEACE", "THREE", "FOUR", "OPEN"]
    chip_w, gap, h = 168, 12, 42
    total = len(labels) * chip_w + (len(labels) - 1) * gap
    x0 = (W - total) // 2
    y0 = 1000
    for i, (label, chip_w_i) in enumerate(zip(labels, [chip_w] * 6)):
        x = x0 + i * (chip_w + gap)
        if i == active:
            draw.rounded_rectangle([x, y0, x + chip_w_i, y0 + h], radius=10,
                                   fill=CYAN)
            text(draw, (x + chip_w_i / 2, y0 + h / 2 - 2), label, 19,
                 BG, bold=True)
        else:
            draw.rounded_rectangle([x, y0, x + chip_w_i, y0 + h], radius=10,
                                   outline="#334155", width=2)
            text(draw, (x + chip_w_i / 2, y0 + h / 2 - 2), label, 19, MUTED)


def overlay(name, title, subtitle, caption, active):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    text(d, (W / 2, 52), "LIVE DEMO  ·  GUIDED WEBCAM RECORDING", 20, GOLD, bold=True)
    text(d, (W / 2, 96), title, 40, CYAN, bold=True)
    text(d, (W / 2, 137), subtitle, 22, MUTED)
    d.rounded_rectangle([314, 152, 1606, 892], radius=6, outline=CYAN, width=2)
    text(d, (W / 2, 940), caption, 27, INK)
    chips(d, active)
    img.save(ASSETS / name)
    return ASSETS / name


def card(name, lines):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = 360
    for s, size, color, bold in lines:
        text(d, (W / 2, y), s, size, color, bold=bold)
        y += int(size * 1.45)
    img.save(ASSETS / name)
    return ASSETS / name


def run(cmd):
    subprocess.run(cmd, cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    CLIPS.mkdir(parents=True, exist_ok=True)
    timeline = json.loads(TIMELINE.read_text())
    labels = [seg["label"] for seg in timeline["segments"]]

    gestures = [
        ("FIST", "0 fingers", "All fingers folded into the palm."),
        ("POINT", "1 finger", "Index finger extended; the others folded."),
        ("PEACE", "2 fingers", "Index and middle fingers in a V."),
        ("THREE", "3 fingers", "Index, middle, and ring fingers extended."),
        ("FOUR", "4 fingers", "Four fingers up; the thumb folded."),
        ("OPEN PALM", "5 fingers", "All five digits extended and spread."),
    ]

    files = []

    intro = card("card_intro.png", [
        ("LIVE DEMO", 26, GOLD, True),
        ("Six gestures, one pipeline", 62, INK, True),
        ("Guided 60-second recording  ·  30 fps", 26, MUTED, False),
    ]).with_name("card_intro.png")
    # Re-draw the intro with the overline above the title.
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    text(d, (W / 2, 390), "LIVE DEMO", 26, GOLD, bold=True)
    text(d, (W / 2, 462), "Six gestures, one pipeline", 64, INK, bold=True)
    text(d, (W / 2, 545), "Guided 60-second recording  ·  30 fps", 26, MUTED)
    text(d, (W / 2, 640), "FIST   ·   POINT   ·   PEACE   ·   THREE   ·   FOUR   ·   OPEN PALM",
         21, CYAN)
    img.save(ASSETS / "card_intro.png")
    intro_video = CLIPS / "intro.mp4"
    run(["ffmpeg", "-y", "-loop", "1", "-i", str(ASSETS / "card_intro.png"),
         "-t", "4.5", "-r", "30", "-vf", "format=yuv420p", "-c:v", "libx264",
         "-preset", "medium", "-crf", "18", str(intro_video)])
    files.append(intro_video)

    starts = [3.0, 13.0, 23.0, 33.0, 43.0, 53.0]
    for i, ((title, sub, caption), start) in enumerate(zip(gestures, starts)):
        ov = overlay(f"overlay_{title.lower().replace(' ', '_')}.png",
                     f"{title}  —  {sub}", "", caption, i)
        out = CLIPS / f"clip_{i}_{title.lower().replace(' ', '_')}.mp4"
        run(["ffmpeg", "-y", "-ss", str(start), "-t", "6.5", "-i", str(VIDEO),
             "-loop", "1", "-i", str(ov),
             "-filter_complex",
             "[0:v]scale=1280:720,setsar=1[v0];"
             "[v0]pad=1920:1080:320:165:color=0x0A1220[bg];"
             "[bg][1:v]overlay=0:0:format=auto,format=yuv420p[out]",
             "-map", "[out]", "-t", "6.5", "-r", "30",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             str(out)])
        files.append(out)

    outro = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(outro)
    text(d, (W / 2, 420), "Six gestures, all recognised.", 56, INK, bold=True)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    text(d, (W / 2, 400), "Six gestures,", 62, CYAN, bold=True)
    text(d, (W / 2, 480), "all recognised.", 62, GREEN, bold=True)
    text(d, (W / 2, 575), "The dashboard shows the live classical pipeline.", 26, MUTED)
    img.save(ASSETS / "card_outro.png")
    outro_video = CLIPS / "outro.mp4"
    run(["ffmpeg", "-y", "-loop", "1", "-i", str(ASSETS / "card_outro.png"),
         "-t", "2.5", "-r", "30", "-vf", "format=yuv420p", "-c:v", "libx264",
         "-preset", "medium", "-crf", "18", str(outro_video)])
    files.append(outro_video)

    list_file = CLIPS / "list.txt"
    list_file.write_text("".join(f"file '{f.name}'\n" for f in files))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
         "-c", "copy", str(ROOT / "video" / "demo_montage.mp4")])
    print("built", ROOT / "video" / "demo_montage.mp4")


if __name__ == "__main__":
    main()
