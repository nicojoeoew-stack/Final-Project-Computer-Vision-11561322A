"""Compose the YouTube thumbnail (1280x720) from a dashboard frame."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "video"
FONT = "/System/Library/Fonts/HelveticaNeue.ttc"
BG_TOP = (7, 14, 26)
BG_BOT = (12, 26, 44)
CYAN = (56, 189, 248)
GOLD = (245, 197, 66)
GREEN = (52, 211, 153)
INK = (229, 237, 247)
MUTED = (148, 163, 184)

W, H = 1280, 720


def f(size, bold=False):
    return ImageFont.truetype(FONT, size, index=1 if bold else 0)


def text(d, xy, s, size, color, bold=False, anchor="la", spacing=4):
    font = f(size, bold)
    d.text(xy, s, font=font, fill=color, anchor=anchor, spacing=spacing)


def gradient():
    img = Image.new("RGB", (W, H), BG_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    return img


def main():
    base = gradient().convert("RGBA")

    # soft glow behind the title
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r, alpha in [(360, 12), (300, 16), (240, 20), (180, 26)]:
        gd.ellipse([120 - r, 330 - r, 120 + r, 330 + r],
                   fill=(56, 189, 248, alpha))
    base.alpha_composite(glow)
    d = ImageDraw.Draw(base, "RGBA")

    # left column
    text(d, (64, 104), "COMPUTER VISION  ·  FINAL PROJECT", 18, GOLD, True)
    text(d, (60, 146), "GestureSense", 82, CYAN, True)
    text(d, (64, 254), "Classical OpenCV", 38, INK, True)
    text(d, (64, 302), "hand gesture recognition", 38, INK, True)
    d.rectangle([64, 372, 384, 375], fill=GOLD)
    text(d, (64, 402), "Fist · Point · Peace · Three · Four · Open Palm",
         18, MUTED)
    text(d, (64, 438), "0–5 fingers  ·  no pretrained models  ·  real-time",
         18, GREEN)

    # author block at the bottom
    text(d, (64, 600), "Nicholas Joe Sumantri", 26, INK, True)
    text(d, (64, 638), "Student ID 11561322A", 21, MUTED)

    # dashboard hand crop on the right
    dash = Image.open(ROOT / "demo" / "frames_final" / "dashboard_55s.png").convert("RGB")
    hand = dash.crop((24, 76, 824, 676))
    hand = hand.resize((560, 420), Image.LANCZOS)
    card_x, card_y = 660, 150
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([card_x - 10, card_y - 10, card_x + 570, card_y + 430],
                         radius=18, fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16))
    base = base.convert("RGBA")
    base.alpha_composite(shadow)
    base = base.convert("RGB")
    d = ImageDraw.Draw(base, "RGBA")

    frame = Image.new("RGBA", (580, 440), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle([0, 0, 579, 439], radius=16, fill=(10, 18, 32, 255),
                         outline=CYAN, width=3)
    frame.paste(hand, (10, 10))
    base.paste(frame, (card_x, card_y), frame)

    text(d, (card_x + 8, card_y + 452), "LIVE DASHBOARD  ·  5 FINGERS", 15, CYAN, True)

    base.save(OUT / "thumbnail.png")
    base.resize((1920, 1080), Image.LANCZOS).save(OUT / "thumbnail_1920.png")
    print("wrote", OUT / "thumbnail.png")


if __name__ == "__main__":
    main()
