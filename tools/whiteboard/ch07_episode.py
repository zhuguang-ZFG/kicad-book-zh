#!/usr/bin/env python3
"""Build the chapter 7 overview episode: 布线.

Visual language matches chapters 4-6: warm paper, orange accents, burned-in
keyword captions, original synthesized BGM, 2.5 s title card.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tmp" / "ch07"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch07-whiteboard-final.mp4"
SR = 48000
LEAD = 2.5
GAP = 0.28
TAIL = 3.0
PAPER = (245, 235, 215)
INK = (29, 40, 38)
ORANGE = (180, 83, 9)
RED = (200, 32, 32)
GREEN = (50, 125, 46)
MUTED = (104, 98, 82)
BOLD = Path("C:/Windows/Fonts/msyhbd.ttc")
REG = Path("C:/Windows/Fonts/msyh.ttc")

CUES = [
    ("c01", "order", "布线顺序：先电源与地，再关键信号，最后普通信号和铺铜。"),
    ("c02", "order", "电源线最粗、分支最多，先布能定下主干道；保险丝两端不是同一网络。"),
    ("c03", "width", "线宽不要凭习惯。按 IPC-2221，载流与温升、铜截面积相关。"),
    ("c04", "width", "外层系数 0.048，内层 0.024；1 安、10 度温升、外层 1 盎司，裸算约 0.30 毫米。"),
    ("c05", "width", "加一半余量取 0.50 毫米。30 毫米长压降约 30 毫伏；0.30 毫米走 2 安，温升约 48 度。"),
    ("c06", "highspeed", "是不是高速，看边沿时间和走线长度，不看时钟频率。"),
    ("c07", "highspeed", "带宽约 0.35 除以边沿时间；FR4 上时延约 6.7 皮秒每毫米。"),
    ("c08", "highspeed", "走线时延超过边沿的 20%，就要按传输线处理。"),
    ("c09", "highspeed", "20 纳秒边沿对应约 600 毫米，本板最长约 30 毫米，不需要阻抗控制。"),
    ("c10", "highspeed", "换成 1 纳秒，门限降到约 30 毫米，本板正好压线，需要重新复核。"),
    ("c11", "corners", "90 度拐角的问题，是多出的铜面积带来附加电容，不是电子来不及转弯。"),
    ("c12", "corners", "0.25 毫米线宽约 20 飞法，时间常数约 0.5 皮秒。"),
    ("c13", "corners", "20 纳秒边沿下，拐角可以忽略，45 度在这里是排版习惯。"),
    ("c14", "corners", "两层板过孔没有残桩；多层板 1.6 毫米残桩约 315 飞法，约 8 皮秒。"),
    ("c15", "reference", "信号走在顶层，返回电流主要在同区域底层地平面。"),
    ("c16", "reference", "底层被槽切断，回流就得绕远路，环路变大，辐射和串扰都增加。"),
    ("c17", "reference", "本板按 0.20 毫米走线，1.6 毫米两层板微带近似约 146 欧，不是 50 欧。"),
    ("c18", "reference", "别把四层板的 50 欧线宽直接搬过来；边沿慢，本板不需要阻抗控制。"),
    ("c19", "check", "交互式布线先用推挤布普通线，关键线锁定；反引号高亮网络，波浪键清除。"),
    ("c20", "check", "每次推挤后检查有没有线被推到不合理的位置。"),
    ("c21", "check", "布线最低标准：飞线清零、电源线宽有计算依据、关键信号参考面连续。"),
    ("c22", "check", "没有悬空天线，DRC 零错误，警告逐条解释。"),
    ("c23", "check", "下一章铺铜与电磁兼容，重点看地平面是否连续，开槽和过孔会不会切断返回路径。"),
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(BOLD if bold else REG), size)


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tts(text: str, mp3: Path) -> None:
    cmd = ["edge-tts", "--voice", "zh-CN-YunyangNeural", "--rate=+3%",
           "--no-progress", "--text", text, "--write-media", str(mp3)]
    for attempt in range(6):
        if attempt:
            time.sleep(5 + attempt * 5)
        mp3.unlink(missing_ok=True)
        try:
            subprocess.run(cmd, check=True, timeout=45,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            continue
        if mp3.exists() and mp3.stat().st_size > 0:
            return
    raise RuntimeError(f"edge-tts failed for: {text[:40]}")


def load_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0


def save_wav(path: Path, pcm: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(pcm, -1, 1) * 32767).astype("<i2").tobytes())


def draw_base(title: str, kicker: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 96), kicker, font=font(28), fill=ORANGE)
    d.text((112, 140), title, font=font(62, True), fill=INK)
    return img, d


def card(d: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], name: str, role: str, desc: str, accent=ORANGE) -> None:
    x, y, w, h = xy
    d.rounded_rectangle((x, y, x + w, y + h), radius=22, outline=(200, 185, 159), width=3)
    d.text((x + 28, y + 24), name, font=font(34, True), fill=accent)
    d.text((x + 28, y + 78), role, font=font(30, True), fill=INK)
    for i, line in enumerate(desc.split("\n")):
        d.text((x + 28, y + 126 + i * 34), line, font=font(23), fill=MUTED)


def draw_order() -> Path:
    img, d = draw_base("布线顺序：先电源，后信号", "第 7 章 · 电流先走，信号后走")
    steps = [
        ("1", "电源与地", "VBUS → +5V → +3V3\n先定主干道", RED),
        ("2", "关键信号", "复位、时钟先占位\n敏感线不绕远", ORANGE),
        ("3", "普通信号", "LED、按键、ISP\n可以绕，最后布", ORANGE),
        ("4", "铺铜与缝合", "地平面最后统一\n短回流、多缝合", GREEN),
    ]
    for i, (no, name, desc, accent) in enumerate(steps):
        x = 120 + i * 348
        d.rounded_rectangle((x, 310, x + 310, 690), radius=20, outline=(200, 185, 159), width=3)
        d.ellipse((x + 24, 334, x + 80, 390), outline=accent, width=4)
        d.text((x + 42, 345), no, font=font(30, True), fill=accent)
        d.text((x + 24, 418), name, font=font(28, True), fill=accent)
        for j, line in enumerate(desc.split("\n")):
            d.text((x + 24, 492 + j * 36), line, font=font(23), fill=INK)
        if i < 3:
            d.line((x + 310, 500, x + 348, 500), fill=MUTED, width=4)
            d.polygon([(x + 348, 500), (x + 336, 492), (x + 336, 508)], fill=MUTED)

    d.rounded_rectangle((120, 780, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 812), "保险丝两端不是同一网络", font=font(32, True), fill=RED)
    d.text((150, 872), "VBUS 与 +5V 必须分开命名；布线时从入口到负载一路核对，不能靠网络名猜。", font=font(27), fill=INK)
    out = ART / "order.png"
    img.save(out)
    return out


def draw_width() -> Path:
    img, d = draw_base("线宽：从电流与温升倒推", "第 7 章 · IPC-2221 与工程余量")
    d.rounded_rectangle((120, 300, 940, 720), radius=18, fill=(36, 40, 36))
    d.text((150, 322), "I = k × ΔT^0.44 × A^0.725", font=font(28, True), fill=(255, 180, 120))
    lines = [
        "k：外层 0.048 / 内层 0.024",
        "A：铜线截面积（mil²）",
        "",
        "1 A、ΔT = 10 °C、外层 1 oz：",
        "A = (1 / (0.048 × 10^0.44))^(1/0.725)",
        "  ≈ 16.3 mil²",
        "W = 16.3 / 1.37 ≈ 11.9 mil ≈ 0.30 mm",
        "",
        "+50% 余量 → 0.45–0.50 mm",
    ]
    for i, line in enumerate(lines):
        color = (210, 210, 210)
        if "0.30 mm" in line:
            color = (255, 210, 120)
        if "余量" in line:
            color = (140, 220, 140)
        d.text((160, 382 + i * 34), line, font=font(23), fill=color)

    x0, y0 = 1000, 300
    d.rounded_rectangle((x0, y0, 1800, 720), radius=18, outline=(200, 185, 159), width=3)
    d.text((x0 + 26, y0 + 20), "外层 / 内层 1 oz，10 °C 温升", font=font(24, True), fill=ORANGE)
    headers = ["电流", "外层", "内层"]
    cols = [x0 + 26, x0 + 176, x0 + 400]
    for c, h in zip(cols, headers):
        d.text((c, y0 + 66), h, font=font(25, True), fill=INK)
    rows = [("0.5 A", "0.12 mm", "0.30 mm"), ("1 A", "0.30 mm", "0.78 mm"),
            ("2 A", "0.78 mm", "2.0 mm"), ("3 A", "1.4 mm", "3.6 mm")]
    for i, (cur, outer, inner) in enumerate(rows):
        yy = y0 + 118 + i * 62
        if i % 2 == 0:
            d.rectangle((x0 + 14, yy - 8, 1786, yy + 44), fill=(238, 228, 207))
        d.text((cols[0], yy), cur, font=font(25), fill=INK)
        d.text((cols[1], yy), outer, font=font(25), fill=ORANGE)
        d.text((cols[2], yy), inner, font=font(25), fill=MUTED)

    d.text((120, 780), "0.30 mm 是 10 °C 温升的裸值，不是推荐值；0.50 mm 是工程余量，不是 DRC 下限。", font=font(25), fill=INK)
    d.text((120, 832), "30 mm、0.50 mm：约 30 mΩ → 1 A 压降约 30 mV；0.30 mm 走 2 A，温升约 48 °C。", font=font(25), fill=RED)
    d.text((120, 884), "电流更大、线更长时，压降会先于温升成为约束；过孔也要按载流并联。", font=font(24), fill=MUTED)
    out = ART / "width.png"
    img.save(out)
    return out


def draw_highspeed() -> Path:
    img, d = draw_base("先算三个数，再决定要不要高速规则", "第 7 章 · 边沿时间，不是时钟频率")
    boxes = [
        ("① 带宽", "BW = 0.35 / RT", "RT：10–90% 上升时间"),
        ("② 时延", "FR4 ≈ 6.7 ps/mm", "约 170 ps/inch，量级"),
        ("③ 判据", "TD > 0.2 × RT", "超过就按传输线处理"),
    ]
    for i, (name, formula, note) in enumerate(boxes):
        x = 120 + i * 600
        d.rounded_rectangle((x, 300, x + 540, 480), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 26, 322), name, font=font(24, True), fill=ORANGE)
        d.text((x + 26, 370), formula, font=font(34, True), fill=INK)
        d.text((x + 26, 430), note, font=font(22), fill=MUTED)

    d.rounded_rectangle((120, 520, 980, 780), radius=16, outline=(200, 185, 159), width=3)
    heads = [("RT", 146), ("带宽", 386), ("TD > 0.2·RT", 646)]
    for text, xx in heads:
        d.text((xx, 532), text, font=font(23, True), fill=ORANGE)
    rows = [("20 ns", "约 18 MHz", "约 600 mm"), ("2 ns", "约 175 MHz", "约 60 mm"),
            ("0.5 ns", "约 700 MHz", "约 15 mm"), ("0.1 ns", "约 3.5 GHz", "约 3 mm")]
    for i, (rt, bw, length) in enumerate(rows):
        yy = 578 + i * 46
        d.text((146, yy), rt, font=font(24), fill=INK)
        d.text((386, yy), bw, font=font(24), fill=INK)
        d.text((646, yy), length, font=font(24), fill=GREEN)

    d.rounded_rectangle((1020, 520, 1800, 780), radius=16, fill=(232, 220, 196))
    d.text((1046, 540), "本板落在哪一格？", font=font(26, True), fill=ORANGE)
    lines = [
        "RT ≈ 20 ns，最长走线 ≈ 30 mm",
        "30 mm 时延 ≈ 200 ps",
        "判据 0.2 × 20 ns = 4 ns",
        "远低于门限 → 不需要阻抗控制",
        "换成 RT = 1 ns：门限 ≈ 30 mm",
        "本板正好压线，必须重新复核",
    ]
    for i, line in enumerate(lines):
        color = GREEN if "不需要" in line else INK
        if "压线" in line:
            color = RED
        d.text((1048, 586 + i * 32), line, font=font(22), fill=color)
    d.text((120, 820), "板子小本身不能保证没问题：判据没变，变的是边沿时间这个输入。", font=font(25), fill=MUTED)
    out = ART / "highspeed.png"
    img.save(out)
    return out


def draw_corners() -> Path:
    img, d = draw_base("45°、90° 与过孔：先看量级", "第 7 章 · 拐角不是电子来不及转弯")
    # left: 90 degree corner
    d.rounded_rectangle((120, 300, 900, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((146, 320), "90° 拐角：多出的铜", font=font(28, True), fill=RED)
    d.line((190, 620, 500, 620), fill=ORANGE, width=16)
    d.line((500, 620, 500, 400), fill=ORANGE, width=16)
    d.rectangle((470, 590, 530, 650), fill=(220, 120, 60))
    d.text((560, 426), "附加电容", font=font(24, True), fill=RED)
    d.text((560, 462), "不是“电子来不及转弯”", font=font(21), fill=MUTED)
    d.text((146, 664), "C ≈ 2 × w(mil) fF", font=font(25, True), fill=INK)
    d.text((146, 700), "0.25 mm ≈ 20 fF ≈ 0.5 ps", font=font(22), fill=INK)
    d.text((146, 732), "0.50 mm ≈ 40 fF ≈ 1 ps", font=font(22), fill=INK)

    # right: two-layer vs multi-layer via
    d.rounded_rectangle((960, 300, 1800, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((986, 320), "过孔：两层无残桩，多层有", font=font(28, True), fill=ORANGE)
    # two-layer stack
    d.rectangle((1000, 400, 1240, 420), fill=(190, 160, 110))
    d.rectangle((1000, 520, 1240, 540), fill=(50, 125, 46))
    d.line((1120, 380, 1120, 560), fill=(90, 90, 90), width=8)
    d.text((1260, 396), "两层：信号只换一次层", font=font(22), fill=INK)
    d.text((1260, 432), "没有残桩，影响 < 1 pF", font=font(22), fill=GREEN)
    # four-layer stack
    d.rectangle((1000, 600, 1240, 614), fill=(190, 160, 110))
    d.rectangle((1000, 640, 1240, 654), fill=(190, 160, 110))
    d.rectangle((1000, 680, 1240, 694), fill=(190, 160, 110))
    d.rectangle((1000, 720, 1240, 734), fill=(50, 125, 46))
    d.line((1080, 580, 1080, 750), fill=(90, 90, 90), width=8)
    d.text((1260, 596), "多层：没走到的孔壁 = 残桩", font=font(22), fill=INK)
    d.text((1260, 632), "≈ 5 fF/mil", font=font(22), fill=RED)
    d.text((1260, 668), "1.6 mm ≈ 315 fF ≈ 8 ps", font=font(22), fill=RED)
    d.text((1260, 704), "高速串行才需要盲埋孔/背钻", font=font(21), fill=MUTED)

    d.text((120, 812), "本板边沿数十 ns：45° 是排版习惯，不是电气要求。", font=font(25), fill=GREEN)
    d.text((120, 860), "纳秒级优先 45°/圆弧；百皮秒级要把拐角、过孔、连接器一起算进阻抗连续性。", font=font(24), fill=MUTED)
    out = ART / "corners.png"
    img.save(out)
    return out


def draw_reference() -> Path:
    img, d = draw_base("回流路径：信号在哪，返回电流也在哪", "第 7 章 · 同时看信号层与参考层")
    d.rounded_rectangle((120, 300, 1060, 740), radius=18, outline=(200, 185, 159), width=3)
    d.text((146, 320), "顶层信号 / 底层地平面", font=font(26, True), fill=ORANGE)
    # driver and trace
    d.rectangle((176, 380, 300, 470), outline=INK, width=4)
    d.text((200, 406), "MCU", font=font(24, True), fill=INK)
    d.line((300, 424, 940, 424), fill=ORANGE, width=10)
    d.text((700, 380), "信号走线", font=font(21), fill=ORANGE)
    # ground plane with slot
    d.rectangle((160, 600, 1000, 668), fill=(214, 230, 210), outline=GREEN, width=4)
    d.rectangle((600, 600, 650, 668), fill=PAPER)
    d.text((160, 690), "完整 GND：回流走最近路径", font=font(22), fill=GREEN)
    d.text((600, 690), "开槽：回流被迫绕行", font=font(22), fill=RED)
    # return arrows short path and detour
    d.line((560, 520, 560, 600), fill=GREEN, width=6)
    d.polygon([(560, 600), (550, 582), (570, 582)], fill=GREEN)
    d.line((920, 440, 920, 600), fill=GREEN, width=6)
    d.polygon([(920, 600), (910, 582), (930, 582)], fill=GREEN)
    d.arc((620, 500, 900, 640), start=200, end=340, fill=RED, width=5)
    d.text((760, 500), "绕远 → 大环路", font=font(20), fill=RED)

    d.rounded_rectangle((1100, 300, 1800, 740), radius=18, outline=(200, 185, 159), width=3)
    d.text((1126, 320), "1.6 mm 两层板：微带近似", font=font(24, True), fill=ORANGE)
    rows = [("0.25 mm", "≈ 138 Ω"), ("0.50 mm", "≈ 112 Ω"), ("1.00 mm", "≈ 86 Ω"), ("0.20 mm（默认）", "≈ 146 Ω")]
    for i, (w, z) in enumerate(rows):
        yy = 384 + i * 56
        d.text((1126, yy), w, font=font(24), fill=INK)
        d.text((1500, yy), z, font=font(24, True), fill=RED if "146" in z else INK)
    d.text((1126, 630), "离 50 Ω 很远；这不影响本板，", font=font(21), fill=MUTED)
    d.text((1126, 664), "因为边沿慢、不需要阻抗控制。", font=font(21), fill=MUTED)
    d.text((1126, 704), "要做 50 Ω：重选线宽、介质与叠层。", font=font(20), fill=ORANGE)

    d.rounded_rectangle((120, 780, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 804), "地平面优先完整，不盲目分割“数字地/模拟地”", font=font(29, True), fill=RED)
    d.text((150, 862), "不要照搬四层板的 50 Ω 线宽；两层板也能做 50 Ω，但必须按叠层和工艺重新核算。", font=font(24), fill=INK)
    out = ART / "reference.png"
    img.save(out)
    return out


def draw_check() -> Path:
    img, d = draw_base("布线完成的最低标准", "第 7 章 · 飞线清零只是开始")
    checks = [
        ("电源线宽", "有计算依据\n入口与 LDO 留 50% 余量", GREEN),
        ("参考面", "关键信号下方连续\n不被槽或分割切断", ORANGE),
        ("过孔与天线", "无孤立过孔\n无悬空铜线、长支线", ORANGE),
        ("DRC", "零错误\n警告逐条解释", GREEN),
    ]
    for i, (name, rule, accent) in enumerate(checks):
        x = 120 + (i % 2) * 860
        y = 300 + (i // 2) * 200
        d.rounded_rectangle((x, y, x + 800, y + 165), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 28, y + 22), name, font=font(36, True), fill=accent)
        for j, line in enumerate(rule.split("\n")):
            d.text((x + 28, y + 74 + j * 36), line, font=font(25), fill=INK)
    d.rounded_rectangle((120, 730, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 754), "推挤与高亮", font=font(30, True), fill=ORANGE)
    d.text((150, 802), "先锁关键线 → 推挤普通线 → 每次复查；反引号高亮同一网络，波浪键清除高亮。", font=font(25), fill=INK)
    d.text((150, 860), "下一章：铺铜与电磁兼容——地平面连续性、过孔、开槽与焊盘。", font=font(25, True), fill=GREEN)
    out = ART / "check.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 7 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "布线", font=font(122, True), fill=INK)
    d.text((120, 630), "先算，再走", font=font(56), fill=MUTED)
    d.text((120, 760), "线宽 · 高速判据 · 拐角与过孔 · 回流路径", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 7 章 · 布线", font=font(30), fill=ORANGE)
    d.text((108, 300), "先算，再走", font=font(96, True), fill=INK)
    d.text((120, 470), "线宽由电流定，45° 由边沿定，回流由参考面定", font=font(34), fill=MUTED)
    d.text((120, 650), "下一章：铺铜与电磁兼容", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "看地平面是否连续，过孔与开槽是否切断返回路径。", font=font(30), fill=MUTED)
    d.text((120, 990), "小电讲电路 · KiCad 10 从入门到精通", font=font(26), fill=MUTED)
    out = ART / "end.png"
    img.save(out)
    return out


def build_audio() -> tuple[Path, list[dict]]:
    AUDIO.mkdir(parents=True, exist_ok=True)
    cues = []
    pcm_parts = [np.zeros(int(LEAD * SR))]
    cursor = LEAD
    for i, (key, scene, text) in enumerate(CUES):
        mp3 = AUDIO / f"{key}.mp3"
        wav = AUDIO / f"{key}.wav"
        if not wav.exists():
            tts(text, mp3)
            run(["ffmpeg", "-y", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(wav)])
            time.sleep(2.0)
        pcm = load_wav(wav)
        dur = len(pcm) / SR
        cues.append({"key": key, "scene": scene, "text": text, "start": cursor, "end": cursor + dur})
        pcm_parts.append(pcm)
        cursor += dur
        if i < len(CUES) - 1:
            pcm_parts.append(np.zeros(int(GAP * SR)))
            cursor += GAP
    pcm_parts.append(np.zeros(int(TAIL * SR)))
    pcm = np.concatenate(pcm_parts)
    out = WORK / "narration.wav"
    save_wav(out, pcm)
    return out, cues


def ass_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int(seconds % 3600 // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def style_keywords(text: str) -> str:
    def paint(pattern: str, color: str, src: str) -> str:
        return re.sub(pattern, lambda m: f"{{\\c{color}&}}{m.group(0)}{{\\c&H262626&}}", src)

    text = paint(
        r"IPC-2221|FR4|DRC|VBUS|\+5V|\+3V3|GND|LDO|MCU|RT|TD|BW|45°|90°",
        "&H0953B4", text,
    )
    text = paint(r"不要|不能|失败|切断|绕远|压线|警告|不是", "&H2020C8", text)
    text = paint(r"先电源|先布|余量|连续|零错误|不需要阻抗控制|排版习惯", "&H2E7D32", text)
    text = re.sub(r"(0\.30 mm|0\.50 mm|0\.20 mm|1\.6 mm|600 毫米|30 毫米|600 mm|60 mm|20 ns|1 ns|20 fF|315 fF|8 ps|0\.5 ps|146 欧|50 欧|48 度|20%|6\.7 皮秒)",
                  lambda m: f"{{\\c&H0953B4&}}{m.group(1)}{{\\c&H262626&}}", text)
    return text


def build_captions(cues: list[dict]) -> Path:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Microsoft YaHei,34,&H00262626,&H00262626,&H00F5EBD7,&H00000000,-1,0,0,0,100,100,0.4,0,1,0,0,5,48,48,18,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""
    lines = [header]
    for cue in cues:
        text = style_keywords(cue["text"])
        lines.append(
            f"Dialogue: 0,{ass_time(cue['start'])},{ass_time(cue['end'])},Cap,,0,0,0,,"
            f"{{\\fad(100,0)\\an5\\pos(960,1028)}}{text}"
        )
    out = WORK / "captions.ass"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def scene_ranges(cues: list[dict]) -> list[tuple[str, Path, float, float]]:
    by_key = {c["key"]: c for c in cues}
    groups = [
        ("order", ["c01", "c02"]),
        ("width", ["c03", "c04", "c05"]),
        ("highspeed", ["c06", "c07", "c08", "c09", "c10"]),
        ("corners", ["c11", "c12", "c13", "c14"]),
        ("reference", ["c15", "c16", "c17", "c18"]),
        ("check", ["c19", "c20", "c21", "c22", "c23"]),
    ]
    ranges = [("title", ART / "title.png", 0.0, LEAD)]
    cursor = LEAD
    for scene, keys in groups:
        end = max(by_key[k]["end"] for k in keys) + 0.28
        ranges.append((scene, ART / f"{scene}.png", cursor, end))
        cursor = end
    total = cues[-1]["end"] + TAIL
    ranges.append(("end", ART / "end.png", cursor, total))
    return ranges


def render_segments(ranges: list[tuple[str, Path, float, float]]) -> Path:
    SEG.mkdir(parents=True, exist_ok=True)
    listfile = SEG / "segments.txt"
    entries = []
    for scene, image, start, end in ranges:
        dur = end - start
        frames = max(1, round(dur * 30))
        out = SEG / f"{scene}.mp4"
        if scene in ("title", "end"):
            cmd = ["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}",
                   "-i", str(image), "-vf",
                   "scale=1920:1080,format=yuv420p,fade=t=in:st=0:d=0.25:color=0xF5EBD7",
                   "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", str(out)]
        else:
            cmd = ["ffmpeg", "-y", "-i", str(image), "-vf",
                   f"scale=2112:1188,zoompan=z='1+0.035*on/{frames}':"
                   "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                   f"d={frames}:s=1920x1080:fps=30,"
                   "format=yuv420p,fade=t=in:st=0:d=0.15:color=0xF5EBD7",
                   "-frames:v", str(frames),
                   "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", str(out)]
        run(cmd)
        entries.append(f"file '{out.as_posix()}'")
    listfile.write_text("\n".join(entries) + "\n", encoding="utf-8")
    return listfile


def mix_audio(narration: Path, total: float) -> Path:
    bgm = ROOT / ".tmp" / "bili" / "background.wav"
    out = WORK / "mix.wav"
    pre = WORK / "mix-pre.wav"
    fade = max(0.0, total - 4.0)
    base_filter = (
        f"[1:a]atrim=duration={total:.3f},volume=-20dB,"
        f"afade=t=in:st=0:d=1.5,afade=t=out:st={fade:.3f}:d=4[mus];"
        "[0:a][mus]amix=inputs=2:duration=first:dropout_transition=0:normalize=0"
    )
    run([
        "ffmpeg", "-y", "-i", str(narration), "-i", str(bgm),
        "-filter_complex", base_filter + "[a]",
        "-map", "[a]", "-ar", "48000", "-ac", "2", str(pre),
    ])
    probe = subprocess.run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(pre),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-",
    ], capture_output=True, text=True)
    s = probe.stderr
    i, j = s.rfind("{"), s.rfind("}")
    if probe.returncode != 0 or i == -1 or j == -1 or j <= i:
        raise RuntimeError(
            f"loudnorm pass1 failed (rc={probe.returncode}):\n{s[-800:]}"
        )
    m = json.loads(s[i:j + 1])
    ln = (
        "loudnorm=I=-16:TP=-1.5:LRA=11:"
        f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
        f"offset={m['target_offset']}:linear=true:print_format=summary"
    )
    run([
        "ffmpeg", "-y", "-i", str(pre),
        "-af", ln,
        "-ar", "48000", "-ac", "2", str(out),
    ])
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--crf", default="18")
    parser.add_argument("--aac", default="192k")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    ART.mkdir(parents=True, exist_ok=True)
    draw_title()
    draw_order()
    draw_width()
    draw_highspeed()
    draw_corners()
    draw_reference()
    draw_check()
    draw_end()
    narration, cues = build_audio()
    captions = build_captions(cues)
    ranges = scene_ranges(cues)
    total = ranges[-1][3]
    print(f"total={total:.3f}s cues={len(cues)}")
    if args.render:
        listfile = render_segments(ranges)
        mix = mix_audio(narration, total)
        captions_filter = str(captions).replace("\\", "/").replace(":", "\\:")
        run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
            "-i", str(mix),
            "-vf", f"ass='{captions_filter}':fontsdir='C\\:/Windows/Fonts'",
            "-t", f"{total:.3f}",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-preset", "medium", "-crf", str(args.crf), "-r", "30", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", str(args.aac), "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(args.out),
        ])
        print(f"OUTPUT={args.out}")


if __name__ == "__main__":
    main()
