#!/usr/bin/env python3
"""Render the 1920x1080 Bilibili cover for the chapter 12 whiteboard cut."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PAPER = (245, 235, 215)
INK = (29, 40, 38)
ORANGE = (180, 83, 9)
GREEN = (50, 125, 46)
RED = (200, 32, 32)
BLUE = (9, 83, 180)
MUTED = (104, 98, 82)
FONT_BOLD = Path("C:/Windows/Fonts/msyhbd.ttc")
FONT_REG = Path("C:/Windows/Fonts/msyh.ttc")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DEFAULT_OUT = ROOT / "yuyu-book" / "dist" / "ch12-bilibili-cover.png"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REG), size)


def box(d: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], label: str, sub: str) -> None:
    x, y, w, h = xy
    d.rounded_rectangle((x, y, x + w, y + h), radius=22, outline=INK, width=5)
    d.text((x + 8, y + h + 10), label, font=font(24, True), fill=ORANGE)
    if sub:
        d.text((x + 78, y + h + 11), sub, font=font(22), fill=INK)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--ratio", choices=("16x9", "4x3"), default="16x9")
    args = parser.parse_args()

    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 8), fill=ORANGE)

    d.text((110, 170), "KiCad 10 教学书 · 第 12 章", font=font(30), fill=ORANGE)
    d.text((104, 236), "五步上电", font=font(180, True), fill=INK)
    d.text((110, 468), "少一步，可能直接烧片", font=font(54, True), fill=RED)

    rows = (
        ("01", "查短路"),
        ("02", "设限流"),
        ("03", "测 VBUS"),
        ("04", "测 +5V"),
        ("05", "测 +3V3"),
    )
    for i, (num, label) in enumerate(rows):
        y = 590 + i * 68
        d.text((110, y), num, font=font(28, True), fill=ORANGE)
        d.text((190, y - 4), label, font=font(34), fill=INK)

    d.text((110, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)

    # Simplified supply path: USB-C -> F1 -> LDO -> ATtiny85, with TP dots.
    box(d, (1060, 420, 170, 120), "J1", "USB-C")
    box(d, (1300, 465, 130, 40), "F1", "保险丝")
    box(d, (1490, 410, 150, 150), "", "")
    box(d, (1700, 370, 140, 230), "", "")
    d.text((1492, 378), "LDO", font=font(24, True), fill=ORANGE)
    d.text((1546, 380), "稳压器", font=font(22), fill=INK)
    d.text((1700, 640), "ATtiny85", font=font(24, True), fill=ORANGE)
    d.text((1060, 760), "实测  5.02 / 4.97 / 3.31 V", font=font(30, True), fill=GREEN)

    d.line((1230, 480, 1300, 485), fill=INK, width=5)
    d.line((1430, 485, 1490, 485), fill=INK, width=5)
    d.line((1640, 485, 1700, 485), fill=INK, width=5)

    d.polygon(((1520, 440), (1520, 530), (1600, 485)), outline=INK)
    d.arc((1085, 450, 1155, 510), 200, 340, fill=INK, width=4)

    # Fuse zigzag.
    pts = [(1315, 485), (1325, 470), (1338, 500), (1351, 470),
           (1364, 500), (1377, 470), (1390, 500), (1400, 485)]
    d.line(pts, fill=INK, width=4)

    # MCU pins and orientation dot.
    for x in range(1720, 1821, 25):
        d.line((x, 370, x, 348), fill=INK, width=4)
        d.line((x, 600, x, 622), fill=INK, width=4)
    d.ellipse((1720, 390, 1736, 406), outline=INK, width=4)

    # Test points.
    for x, color, name in ((1260, RED, "TP1"), (1460, ORANGE, "TP2"), (1668, BLUE, "TP3")):
        d.ellipse((x - 7, 473, x + 7, 487), fill=color)
        d.text((x - 18, 505), name, font=font(22, True), fill=color)

    # Ground return.
    d.line((1565, 560, 1565, 700), fill=INK, width=5)
    for y, half in ((700, 48), (714, 30), (728, 12)):
        d.line((1565 - half, y, 1565 + half, y), fill=INK, width=5)
    d.text((1628, 684), "GND", font=font(24, True), fill=ORANGE)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.ratio == "4x3":
        art = img.resize((1200, 675), Image.LANCZOS)
        canvas = Image.new("RGB", (1200, 900), PAPER)
        canvas.paste(art, (0, 112))
        img = canvas
        if args.out == DEFAULT_OUT:
            args.out = DEFAULT_OUT.with_name("ch12-bilibili-cover-4x3.png")
    img.save(args.out)
    print(f"OUTPUT={args.out}")


if __name__ == "__main__":
    main()
