"""GestureSense final-project video.

Two Manim scenes are rendered separately and joined with a live-demo
montage:

    PartA  title, problem, pipeline, segmentation, geometry, counting
    PartC  results, applications, future work, closing

Render (from the project root):

    tools/manim-env/bin/manim -r 1920,1080 --fps 30 video/scene.py PartA
    tools/manim-env/bin/manim -r 1920,1080 --fps 30 video/scene.py PartC
"""

from manim import *

# ---------------------------------------------------------------------------
# Palette and type
# ---------------------------------------------------------------------------
BG = "#0A1220"
PANEL = "#111C2E"
CYAN = "#38BDF8"
GOLD = "#F5C542"
GREEN = "#34D399"
RED = "#F87171"
MAGENTA = "#E879F9"
MUTED = "#94A3B8"
INK = "#E5EDF7"
FONT = "Helvetica Neue"


def T(text, size=28, color=INK, weight=NORMAL, **kwargs):
    return Text(text, font=FONT, font_size=size, color=color,
                weight=weight, **kwargs)


def card(width, height, color=CYAN, radius=0.12, opacity=0.07):
    return RoundedRectangle(
        width=width, height=height, corner_radius=radius,
        stroke_color=color, stroke_width=1.6,
        fill_color=color, fill_opacity=opacity,
    )


class Base(Scene):
    def setup(self):
        self.camera.background_color = BG

    def caption(self, text):
        c = T(text, 21, MUTED)
        c.to_edge(DOWN, buff=0.28)
        self.play(FadeIn(c, shift=UP * 0.05), run_time=0.3)
        return c

    def clear(self):
        if self.mobjects:
            self.play(*[FadeOut(m, run_time=0.4) for m in self.mobjects])


# ---------------------------------------------------------------------------
# Part A - problem, method
# ---------------------------------------------------------------------------
class PartA(Base):
    def construct(self):
        for name, fn in [
            ("title", self.title_card),
            ("problem", self.problem),
            ("gestures", self.gestures),
            ("pipeline", self.pipeline),
            ("segmentation", self.segmentation),
            ("geometry", self.geometry),
            ("counting", self.counting),
        ]:
            print(f"SECTION {name} {self.renderer.time:.2f}", flush=True)
            fn()
        print(f"SECTION end {self.renderer.time:.2f}", flush=True)

    # -- title ------------------------------------------------------------
    def title_card(self):
        glow = Circle(radius=2.9, stroke_color=CYAN, stroke_width=1,
                      stroke_opacity=0.18, fill_color=CYAN,
                      fill_opacity=0.03).move_to(UP * 0.7)
        over = T("COMPUTER VISION  ·  FINAL PROJECT", 21, GOLD)
        over.to_edge(UP, buff=0.85)
        title = T("GestureSense", 96, CYAN, weight=BOLD).move_to(UP * 1.45)
        subtitle = T("Recognising 0–5 fingers with classical OpenCV", 33, INK)
        subtitle.next_to(title, DOWN, buff=0.28)
        rule = Line(LEFT * 4.2, RIGHT * 4.2, color=GOLD, stroke_width=2)
        rule.next_to(subtitle, DOWN, buff=0.42)
        author = T("Nicholas Joe Sumantri   ·   11561322A", 26, INK)
        author.next_to(rule, DOWN, buff=0.42)
        tag = T("No MediaPipe.  No pretrained models.", 21, MUTED)
        tag.next_to(author, DOWN, buff=0.22)

        self.play(FadeIn(glow, run_time=0.8))
        self.play(FadeIn(over, shift=DOWN * 0.1), run_time=0.5)
        self.play(FadeIn(title, scale=0.92), run_time=1.0)
        self.play(Write(subtitle), run_time=0.8)
        self.play(Create(rule), run_time=0.5)
        self.play(FadeIn(author, shift=UP * 0.08), run_time=0.5)
        self.play(FadeIn(tag), run_time=0.4)
        self.wait(7.8)
        self.clear()

    # -- problem ----------------------------------------------------------
    def problem(self):
        head = T("Why touchless interaction?", 42, INK, weight=BOLD)
        head.to_edge(UP, buff=0.62)

        items = [
            ("Keyboards and touchscreens are not always convenient.",
             CYAN),
            ("Hands are a natural way to count, point, and signal.",
             GREEN),
            ("Learned models hide the classical pipeline that makes them work.",
             GOLD),
        ]
        rows = VGroup()
        for text, color in items:
            dot = Dot(radius=0.055, color=color)
            label = T(text, 25, INK)
            row = VGroup(dot, label).arrange(RIGHT, buff=0.32,
                                            aligned_edge=DOWN)
            rows.add(row)
        rows.arrange(DOWN, buff=0.55, aligned_edge=LEFT)
        rows.next_to(head, DOWN, buff=0.75).shift(RIGHT * 0.1)

        goal_box = card(11.8, 1.15, GOLD, radius=0.14)
        goal_box.to_edge(DOWN, buff=1.35)
        goal = T("Goal: six static gestures from classical image processing only.",
                 25, GOLD)
        goal.move_to(goal_box)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        for row in rows:
            self.play(FadeIn(row, shift=RIGHT * 0.12), run_time=0.45)
            self.wait(1.1)
        self.play(FadeIn(goal_box), FadeIn(goal), run_time=0.6)
        cap = self.caption("Six labels: Fist, Point, Peace, Three, Four, Open Palm.")
        self.wait(7.2)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- gesture cards ----------------------------------------------------
    def gestures(self):
        head = T("Six static gestures", 42, INK, weight=BOLD)
        head.to_edge(UP, buff=0.62)

        names = ["FIST", "POINT", "PEACE", "THREE", "FOUR", "OPEN\nPALM"]
        colors = [CYAN, GREEN, GOLD, CYAN, GREEN, GOLD]
        cards = VGroup()
        for i, (name, color) in enumerate(zip(names, colors)):
            box = card(2.02, 2.45, color, radius=0.14, opacity=0.06)
            num = T(str(i), 62, color, weight=BOLD)
            label = T(name, 20, INK, line_spacing=0.85)
            group = VGroup(num, label).arrange(DOWN, buff=0.22)
            group.move_to(box)
            cards.add(VGroup(box, group))
        cards.arrange(RIGHT, buff=0.15).move_to(UP * 0.05)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.15) for c in cards],
                              lag_ratio=0.12), run_time=1.3)
        cap = self.caption("Count the extended fingers: 0, 1, 2, 3, 4, or 5.")
        self.wait(8.8)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- pipeline ---------------------------------------------------------
    def pipeline(self):
        head = T("Processing pipeline", 42, INK, weight=BOLD)
        head.to_edge(UP, buff=0.55)

        steps = [
            "Camera frame  →  centre crop  →  960 × 720",
            "Region of interest  +  YCrCb / HSV skin mask",
            "Morphology  →  largest hand contour",
            "Distance transform  →  palm centre and radius",
            "Arc-length fingertip peaks  +  convexity defects",
            "Fusion rule  →  21-frame majority vote  →  label",
        ]
        boxes = VGroup()
        for i, text in enumerate(steps):
            box = card(10.6, 0.60, CYAN if i % 2 == 0 else GOLD,
                       radius=0.10, opacity=0.06)
            label = T(text, 22, INK)
            label.move_to(box)
            boxes.add(VGroup(box, label))
        boxes.arrange(DOWN, buff=0.16)
        boxes.move_to(UP * 0.02).shift(DOWN * 0.15)

        arrows = VGroup()
        for a, b in zip(boxes[:-1], boxes[1:]):
            arrows.add(Arrow(a.get_bottom(), b.get_top(), buff=0.05,
                             color=MUTED, stroke_width=2.2,
                             max_tip_length_to_length_ratio=0.25))

        note = T("No pretrained weights  ·  real-time on a laptop CPU",
                 21, GREEN)
        note.to_edge(DOWN, buff=1.05)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        for i, box in enumerate(boxes):
            self.play(FadeIn(box, shift=RIGHT * 0.08), run_time=0.32)
            if i < len(arrows):
                self.play(Create(arrows[i]), run_time=0.14)
        self.play(FadeIn(note), run_time=0.5)
        self.wait(5.2)
        cap = self.caption("Every block is a classical OpenCV operation.")
        self.wait(5.0)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- segmentation -----------------------------------------------------
    def segmentation(self):
        head = T("1 · Skin segmentation", 42, INK, weight=BOLD)
        head.to_edge(UP, buff=0.55)

        raw = ImageMobject("report/figures/step1_input_four.png")
        raw.height = 3.0
        raw.move_to(LEFT * 2.55 + DOWN * 0.28)
        raw_label = T("Input + ROI", 21, MUTED).next_to(raw, UP, buff=0.18)

        mask = ImageMobject("report/figures/step2_mask_four.png")
        mask.height = 3.0
        mask.move_to(RIGHT * 2.55 + DOWN * 0.28)
        mask_label = T("YCrCb ∩ HSV mask", 21, MUTED).next_to(mask, UP, buff=0.18)
        mask_border = SurroundingRectangle(mask, color=CYAN, buff=0,
                                           stroke_width=1.4)

        formula = T("M = YCrCb ∩ HSV   →   clean binary mask", 30, INK)
        formula.next_to(raw, DOWN, buff=0.30).set_x(0)

        tags = VGroup(
            T("chroma is stable across lighting", 18, CYAN),
            T("saturation rejects pale walls", 18, GOLD),
        ).arrange(RIGHT, buff=1.1).next_to(formula, DOWN, buff=0.17).set_x(0)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        self.play(FadeIn(raw), FadeIn(raw_label), run_time=0.6)
        self.play(FadeIn(mask), FadeIn(mask_border), FadeIn(mask_label),
                  run_time=0.7)
        self.play(Write(formula), run_time=0.7)
        self.play(FadeIn(tags), run_time=0.4)
        cap = self.caption("Open and close remove speckle without bridging the fingers.")
        self.wait(7.2)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- geometry ---------------------------------------------------------
    def geometry(self):
        head = T("2 · Palm, fingertips, and valleys", 42, INK, weight=BOLD)
        head.to_edge(UP, buff=0.55)

        img = ImageMobject("report/figures/step3_analysis_four.png")
        img.height = 4.55
        img.move_to(LEFT * 3.45 + DOWN * 0.12)
        border = SurroundingRectangle(img, color=CYAN, buff=0,
                                      stroke_width=1.4)

        legend_items = [
            ("Contour", GREEN),
            ("Convex hull", CYAN),
            ("Finger valleys", RED),
            ("Palm circle", GOLD),
            ("Fingertips", MAGENTA),
        ]
        legend = VGroup()
        for name, color in legend_items:
            swatch = Line(LEFT * 0.22, RIGHT * 0.22, color=color,
                          stroke_width=4)
            label = T(name, 24, INK)
            legend.add(VGroup(swatch, label).arrange(RIGHT, buff=0.24))
        legend.arrange(DOWN, buff=0.34, aligned_edge=LEFT)
        legend.move_to(RIGHT * 3.35 + DOWN * 0.12)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        self.play(FadeIn(img), Create(border), run_time=0.7)
        for item in legend:
            self.play(FadeIn(item, shift=RIGHT * 0.08), run_time=0.25)
            self.wait(0.35)
        cap = self.caption("Distance transform fixes the scale; defects find the gaps.")
        self.wait(9.4)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- counting ---------------------------------------------------------
    def counting(self):
        head = T("3 · Counting and stabilising", 42, INK, weight=BOLD)
        head.to_edge(UP, buff=0.55)

        rules = [
            ("no fingertip peaks   →   count = 0", CYAN),
            ("≤ 1 finger valley   →   count = number of tips", GREEN),
            ("≥ 2 valleys   →   count = min(valleys + 1, 5)", GOLD),
        ]
        rows = VGroup()
        for text, color in rules:
            box = card(9.2, 0.80, color, radius=0.10, opacity=0.06)
            formula = T(text, 28, INK)
            formula.move_to(box)
            rows.add(VGroup(box, formula))
        rows.arrange(DOWN, buff=0.22).move_to(UP * 0.95)

        vote_label = T("21-frame majority vote", 23, INK)
        vote_label.move_to(DOWN * 1.25 + LEFT * 2.7)
        cells = VGroup()
        for i in range(21):
            color = CYAN if i < 16 else MUTED
            cells.add(RoundedRectangle(width=0.17, height=0.30,
                                       corner_radius=0.03,
                                       stroke_width=0,
                                       fill_color=color, fill_opacity=0.85))
        cells.arrange(RIGHT, buff=0.05).next_to(vote_label, RIGHT, buff=0.35)
        vote_note = T("= 0.7 s at 30 fps  →  stable label", 20, MUTED)
        vote_note.next_to(cells, DOWN, buff=0.14).align_to(cells, LEFT)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        for row in rows:
            self.play(FadeIn(row, shift=RIGHT * 0.08), run_time=0.45)
            self.wait(0.9)
        self.play(FadeIn(vote_label), run_time=0.35)
        self.play(LaggedStart(*[FadeIn(c, scale=0.8) for c in cells],
                              lag_ratio=0.025), run_time=0.8)
        self.play(FadeIn(vote_note), run_time=0.35)
        cap = self.caption("Confidence is the fraction of votes for the winning count.")
        self.wait(7.4)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()


# ---------------------------------------------------------------------------
# Part C - results, discussion, closing
# ---------------------------------------------------------------------------
class PartC(Base):
    def construct(self):
        for name, fn in [
            ("results", self.results),
            ("applications", self.applications),
            ("future", self.future),
            ("outro", self.outro),
        ]:
            print(f"SECTION {name} {self.renderer.time:.2f}", flush=True)
            fn()
        print(f"SECTION end {self.renderer.time:.2f}", flush=True)

    # -- results ----------------------------------------------------------
    def results(self):
        head = T("Results · 60-second guided recording", 40, INK, weight=BOLD)
        head.to_edge(UP, buff=0.62)

        stats = [
            ("97.3%", "of all labelled frames", CYAN),
            ("100%", "stable frames (897/897)", GREEN),
            ("72 fps", "at 960 × 720", GOLD),
        ]
        cards = VGroup()
        for value, label, color in stats:
            box = card(4.0, 2.55, color, radius=0.16, opacity=0.06)
            big = T(value, 56, color, weight=BOLD)
            small = T(label, 20, INK)
            group = VGroup(big, small).arrange(DOWN, buff=0.20)
            group.move_to(box)
            cards.add(VGroup(box, group))
        cards.arrange(RIGHT, buff=0.35).move_to(UP * 0.45)

        note = T("Every error falls inside the 0.7 s filter settling window.",
                 23, MUTED)
        note.next_to(cards, DOWN, buff=0.50)

        recalls = ["FIST 150/150", "POINT 150/150", "PEACE 150/150",
                   "THREE 150/150", "FOUR 150/150", "OPEN 147/147"]
        chips = VGroup()
        for text in recalls:
            box = card(1.95, 0.46, GREEN, radius=0.08, opacity=0.05)
            label = T(text, 16, GREEN).move_to(box)
            chips.add(VGroup(box, label))
        chips.arrange(RIGHT, buff=0.07).next_to(note, DOWN, buff=0.42)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.12) for c in cards],
                              lag_ratio=0.18), run_time=1.1)
        self.play(FadeIn(note), run_time=0.5)
        self.play(FadeIn(chips, shift=UP * 0.08), run_time=0.7)
        cap = self.caption("Stable recall: every class is perfect after settling.")
        self.wait(8.0)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- applications -----------------------------------------------------
    def applications(self):
        head = T("Applications", 42, INK, weight=BOLD)
        head.to_edge(UP, buff=0.6)

        items = [
            ("Presentation control", "One finger advances, two go back."),
            ("Touchless media", "Play, pause, volume, and mute."),
            ("Assistive interaction", "A reliable contactless switch."),
            ("Sign-language education", "Instant feedback on hand shapes."),
        ]
        cards = VGroup()
        for i, (title, detail) in enumerate(items):
            box = card(5.9, 1.5, CYAN if i % 2 == 0 else GOLD,
                       radius=0.12, opacity=0.05)
            number = T(str(i + 1), 30, CYAN if i % 2 == 0 else GOLD,
                       weight=BOLD)
            text = VGroup(T(title, 24, INK, weight=BOLD),
                          T(detail, 19, MUTED)).arrange(DOWN, buff=0.10,
                                                        aligned_edge=LEFT)
            group = VGroup(number, text).arrange(RIGHT, buff=0.35)
            group.move_to(box)
            cards.add(VGroup(box, group))
        cards.arrange_in_grid(rows=2, cols=2, buff=(0.35, 0.30))
        cards.move_to(DOWN * 0.15)

        note = T("No GPU  ·  one hand  ·  one explainable pipeline", 20, MUTED)
        note.next_to(cards, DOWN, buff=0.55)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.10) for c in cards],
                              lag_ratio=0.18), run_time=1.0)
        self.play(FadeIn(note), run_time=0.4)
        cap = self.caption("Lightweight, explainable, and easy to embed.")
        self.wait(8.6)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- limitations / future ---------------------------------------------
    def future(self):
        head = T("Limitations and future work", 40, INK, weight=BOLD)
        head.to_edge(UP, buff=0.58)

        left_box = card(6.0, 4.1, RED, radius=0.14, opacity=0.04)
        left_box.move_to(LEFT * 3.25 + DOWN * 0.25)
        left_title = T("Limitations", 26, RED, weight=BOLD)
        left_title.next_to(left_box.get_top(), DOWN, buff=0.28)
        left_items = VGroup(
            T("Colour thresholds tuned to one room", 20, INK),
            T("Fixed ROI and upright pose", 20, INK),
            T("Static, single-hand gestures only", 20, INK),
            T("0.7 s settling delay", 20, INK),
        ).arrange(DOWN, buff=0.32, aligned_edge=LEFT)
        left_items.next_to(left_title, DOWN, buff=0.40).align_to(left_box, LEFT).shift(RIGHT * 0.35)

        right_box = card(6.0, 4.1, GREEN, radius=0.14, opacity=0.04)
        right_box.move_to(RIGHT * 3.25 + DOWN * 0.25)
        right_title = T("Next steps", 26, GREEN, weight=BOLD)
        right_title.next_to(right_box.get_top(), DOWN, buff=0.28)
        right_items = VGroup(
            T("Adaptive skin calibration", 20, INK),
            T("Rotation normalisation", 20, INK),
            T("Dynamic gesture sequences", 20, INK),
            T("Compare with a learned baseline", 20, INK),
        ).arrange(DOWN, buff=0.32, aligned_edge=LEFT)
        right_items.next_to(right_title, DOWN, buff=0.40).align_to(right_box, LEFT).shift(RIGHT * 0.35)

        self.play(FadeIn(head, shift=DOWN * 0.1), run_time=0.5)
        self.play(FadeIn(left_box), FadeIn(left_title), run_time=0.5)
        self.play(FadeIn(left_items, shift=RIGHT * 0.06), run_time=0.6)
        self.play(FadeIn(right_box), FadeIn(right_title), run_time=0.5)
        self.play(FadeIn(right_items, shift=RIGHT * 0.06), run_time=0.6)
        cap = self.caption("Classical geometry plus temporal filtering is a strong baseline.")
        self.wait(9.6)
        self.play(FadeOut(cap), run_time=0.25)
        self.clear()

    # -- closing ----------------------------------------------------------
    def outro(self):
        line1 = T("Classical vision.", 58, CYAN, weight=BOLD)
        line2 = T("Real-time results.", 58, GOLD, weight=BOLD)
        pair = VGroup(line1, line2).arrange(DOWN, buff=0.16)
        pair.move_to(UP * 1.15)

        rule = Line(LEFT * 3.4, RIGHT * 3.4, color=MUTED, stroke_width=1.2)
        rule.next_to(pair, DOWN, buff=0.45)
        author = T("Nicholas Joe Sumantri   ·   11561322A", 24, INK)
        author.next_to(rule, DOWN, buff=0.40)
        note = T("Report, source code, and captions in the description.", 21, MUTED)
        note.next_to(author, DOWN, buff=0.28)

        self.play(FadeIn(pair, shift=UP * 0.15), run_time=0.9)
        self.play(Create(rule), run_time=0.4)
        self.play(FadeIn(author), run_time=0.4)
        self.play(FadeIn(note), run_time=0.4)
        self.wait(7.6)
        self.clear()
