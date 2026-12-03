#!/usr/bin/env python3
"""Build the chapter 8 overview episode: 铺铜与电磁兼容.

Visual language matches chapters 4-7: warm paper, orange accents, burned-in
keyword captions, original synthesized BGM, 2.5 s title card.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tmp" / "ch08"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch08-whiteboard-final.mp4"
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
    ("c01", "pour", "铺铜不是为了填满空白，而是给回流电流一条连续的低阻抗路径；先检查地平面有没有被切断。"),
    ("c02", "pour", "焊盘连接有三种：热焊盘、实心连接、无连接。手焊的地焊盘用热焊盘，电气连通，又不至于焊不动。"),
    ("c03", "pour", "电源和大电流地建议实心连接；普通信号地可以用热焊盘，按焊接和电流需求选。"),
    ("c04", "pour", "铺铜顺序：先底层 GND，再顶层 GND，然后打缝合过孔，最后铺电源区。"),
    ("c06", "stitch", "两层都铺 GND，不等于同一个低阻抗平面；只靠少数过孔连接，回流会在过孔处集中。"),
    ("c07", "stitch", "缝合过孔沿板边和连接器周围布置，间距通常三到五毫米；过孔必须同时落到两层的同网络填充铜上。"),
    ("c08", "stitch", "过孔的网络由它实际压到的对象决定：压走线或焊盘，取该网络并自动更新。"),
    ("c09", "stitch", "只压铺铜，取铺铜网络，而且不会自动更新；什么都没压到，就是无网络。"),
    ("c10", "stitch", "所以给过孔标 GND 本身没有连通作用；要看属性里的 Net，再逐层确认铜皮。"),
    ("c11", "stitch", "无网络的孤立过孔不要只靠 DRC 识别；Unconnected Items 只能做交叉检查。"),
    ("c12", "return", "每个信号电流都有等大反向的返回电流，它总走阻抗最低的路径；低频可能抄近路，高频贴着信号正下方。"),
    ("c13", "return", "地平面被长槽切断，回流只能绕过槽端，环路变大，辐射、接收干扰和串扰都会增加。"),
    ("c14", "return", "常见切断动作：开长槽、数字地和模拟地只单点连接、留下细长的脖子、过孔密到把铜切成网格。"),
    ("c15", "return", "两层板特别容易误会：两面都铺 GND，不代表参考面连续；缝合过孔只能连接实际存在的铜。"),
    ("c17", "width", "参考面要完整，可以拆成两个数字：信号线两侧各留至少三倍介质厚度。"),
    ("c18", "width", "1.6 毫米两层板，介质约 1.5 毫米，两侧各要约 4.5 毫米铜；一个 6 毫米缺口就吃掉一侧裕量。"),
    ("c20", "width", "相邻信号线间距超过三倍线宽，耦合大约降到 1%；缩到一个线宽，耦合会超过 10%。包地之前先拉间距。"),
    ("c21", "antenna", "天线净空是射频模块的硬约束；本板没有射频模块，不要为了留净空凭空挖掉地平面。"),
    ("c22", "antenna", "以 2.4G 模块为例：天线区域下方所有层禁铜，前方不放电池、金属外壳和螺丝，具体尺寸以数据手册为准。"),
    ("c24", "antenna", "EMC 分源、路径、受体三层；本板适用完整地平面和缝合过孔。"),
    ("c24b", "antenna", "USB 只供电，不照搬数据线共模方案；VBUS 和 CC 的 ESD、浪涌防护按接口风险评估。"),
    ("c25", "check", "本板检查：按 B 重新填充，切换 F.Cu 和 B.Cu，沿 PB3、PB4、RESET、ISP 看正下方 GND 是否连续。"),
    ("c26", "check", "在可疑断口量剩余铜宽，对照约 4.5 毫米，追问返回电流走哪条路回去。"),
    ("c27", "check", "铺铜后逐项确认：GND 焊盘都连到铺铜，没有小于最小岛的孤立铜，过孔两端都在同网络填充铜上。"),
    ("c28", "check", "测试点和调试口不能被铺铜短路；DRC 要零错误，但零错误不等于回流正确，参考面仍需人工确认。"),
    ("c29", "check", "下一章运行 DRC，把工厂能力写进规则；每条违规都要对应到具体对象和数值。"),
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


def draw_pour() -> Path:
    img, d = draw_base("铺铜：先给回流一条路", "第 8 章 · 连接方式、顺序与最小岛")
    cards = [
        ("热焊盘", "手焊 GND 默认", "焊盘四周留缺口\n铜桥连接，少吸热", ORANGE),
        ("实心连接", "电源 / 大电流地", "铜皮完全重叠\n低阻抗，散热快", GREEN),
        ("无连接", "隔离测试点 / 天线", "同网络也不连\n仍保持异网间距", RED),
    ]
    for i, (name, role, desc, accent) in enumerate(cards):
        x = 120 + i * 570
        d.rounded_rectangle((x, 300, x + 520, 620), radius=20, outline=(200, 185, 159), width=3)
        d.text((x + 28, 322), name, font=font(34, True), fill=accent)
        d.text((x + 28, 378), role, font=font(25, True), fill=INK)
        # pad + copper sketch
        cx, cy = x + 260, 500
        d.ellipse((cx - 58, cy - 58, cx + 58, cy + 58), fill=(214, 230, 210), outline=GREEN, width=4)
        d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=PAPER, outline=INK, width=3)
        if i == 0:
            for ang in range(0, 360, 90):
                a = math.radians(ang + 45)
                d.line((cx + 30 * math.cos(a), cy + 30 * math.sin(a),
                        cx + 58 * math.cos(a), cy + 58 * math.sin(a)), fill=GREEN, width=8)
        elif i == 1:
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=ORANGE, outline=ORANGE)
        else:
            d.ellipse((cx - 42, cy - 42, cx + 42, cy + 42), outline=PAPER, width=10)
            d.ellipse((cx - 58, cy - 58, cx + 58, cy + 58), outline=RED, width=3)
        for j, line in enumerate(desc.split("\n")):
            d.text((x + 28, 556 + j * 28), line, font=font(20), fill=MUTED)

    d.rounded_rectangle((120, 660, 1800, 790), radius=18, fill=(232, 220, 196))
    d.text((146, 676), "铺铜顺序", font=font(24, True), fill=ORANGE)
    steps = ["底层 GND", "顶层 GND", "缝合过孔", "电源区", "填充 + DRC"]
    for i, name in enumerate(steps):
        x = 146 + i * 322
        d.text((x, 722), f"{i + 1}  {name}", font=font(27, True), fill=INK)
        if i < 4:
            d.text((x + 242, 718), "→", font=font(28, True), fill=MUTED)

    d.rounded_rectangle((120, 820, 1800, 950), radius=18, outline=(200, 185, 159), width=3)
    d.text((146, 838), "最小岛只清理“已接网络”的孤立铜；完全没接焊盘/过孔的铺铜，不会被自动删除。", font=font(24), fill=RED)
    d.text((146, 886), "清除间距同时有多项设定时取较大值；热焊盘间隙与辐条宽度影响焊接和连接阻抗。", font=font(22), fill=MUTED)
    out = ART / "pour.png"
    img.save(out)
    return out


def draw_stitch() -> Path:
    img, d = draw_base("缝合过孔：网络名不等于连通", "第 8 章 · 两端都要落在同网络铜上")
    # left: two-layer cross section
    d.rounded_rectangle((120, 300, 940, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((146, 320), "两层板剖面：过孔必须落到铜上", font=font(27, True), fill=ORANGE)
    d.rectangle((170, 390, 900, 418), fill=(214, 230, 210), outline=GREEN, width=3)
    d.rectangle((170, 640, 700, 668), fill=(214, 230, 210), outline=GREEN, width=3)
    d.rectangle((820, 640, 900, 668), fill=(214, 230, 210), outline=GREEN, width=3)
    d.rectangle((170, 418, 900, 640), fill=(236, 226, 205), outline=(200, 185, 159), width=2)
    d.text((190, 366), "顶层 GND 铜", font=font(21), fill=GREEN)
    d.text((190, 676), "底层 GND 铜", font=font(21), fill=GREEN)
    d.text((640, 600), "B 下方无铜", font=font(18, True), fill=RED)
    d.text((600, 500), "FR4", font=font(22), fill=MUTED)
    for x, label, color in [(450, "过孔 A", GREEN), (760, "过孔 B", RED)]:
        d.line((x, 380, x, 680), fill=(90, 90, 90), width=12)
        d.ellipse((x - 24, 366, x + 24, 414), outline=color, width=4)
        d.ellipse((x - 24, 644, x + 24, 692), outline=color, width=4)
        d.text((x - 42, 704), label, font=font(21, True), fill=color)
    d.text((146, 548), "A：两端都压铜 → 连通", font=font(21), fill=GREEN)
    d.text((146, 590), "B：只压顶层 → 没连通", font=font(21), fill=RED)

    # right: net determination
    d.rounded_rectangle((1000, 300, 1800, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((1026, 320), "过孔网络由实际压到的对象决定", font=font(25, True), fill=ORANGE)
    rows = [
        ("压走线 / 焊盘", "取该网络，自动更新", GREEN),
        ("只压铺铜", "取铺铜网络，不自动更新", ORANGE),
        ("什么都没压到", "无网络，不是连接", RED),
    ]
    for i, (where, result, color) in enumerate(rows):
        y = 386 + i * 112
        d.rounded_rectangle((1026, y, 1774, y + 92), radius=14, fill=(238, 228, 207))
        d.text((1048, y + 12), where, font=font(23, True), fill=INK)
        d.text((1048, y + 50), result, font=font(22), fill=color)
    d.text((1026, 730), "孤立无网络过孔：DRC 不一定报，需逐层人工看。", font=font(20), fill=RED)

    d.rounded_rectangle((120, 800, 1800, 950), radius=18, fill=(232, 220, 196))
    d.text((146, 820), "间距通常 3–5 mm：沿板边、连接器周围布一圈；过密也可能把地平面切碎。", font=font(24), fill=INK)
    d.text((146, 872), "Unconnected Items 只做交叉检查；“给过孔标 GND”本身没有连通作用。", font=font(22), fill=MUTED)
    out = ART / "stitch.png"
    img.save(out)
    return out


def draw_return() -> Path:
    img, d = draw_base("回流路径：信号去哪，电流从哪回", "第 8 章 · 低频看电阻，高频看电感")
    # left: signal over plane with slot
    d.rounded_rectangle((120, 300, 1080, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((146, 320), "顶层信号 / 底层 GND：槽把回流逼绕路", font=font(26, True), fill=ORANGE)
    d.rectangle((176, 390, 300, 470), outline=INK, width=4)
    d.text((200, 414), "MCU", font=font(22, True), fill=INK)
    d.line((300, 430, 1010, 430), fill=ORANGE, width=10)
    d.text((700, 386), "信号走线", font=font(21), fill=ORANGE)
    d.rectangle((160, 620, 1040, 688), fill=(214, 230, 210), outline=GREEN, width=4)
    d.rectangle((590, 620, 650, 688), fill=PAPER)
    d.text((160, 710), "完整 GND：回流走最近路径", font=font(21), fill=GREEN)
    d.text((590, 710), "开槽：回流被迫绕行", font=font(21), fill=RED)
    d.line((520, 520, 520, 620), fill=GREEN, width=7)
    d.polygon([(520, 620), (508, 600), (532, 600)], fill=GREEN)
    d.line((940, 450, 940, 620), fill=GREEN, width=7)
    d.polygon([(940, 620), (928, 600), (952, 600)], fill=GREEN)
    d.arc((640, 500, 920, 660), start=200, end=340, fill=RED, width=6)
    d.text((760, 496), "绕远 → 大环路", font=font(21), fill=RED)

    # right: frequency behavior + cutting actions
    d.rounded_rectangle((1120, 300, 1800, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((1146, 320), "返回电流怎么选路", font=font(25, True), fill=ORANGE)
    d.text((1146, 372), "低频：电阻最小，可能抄近路", font=font(22), fill=INK)
    d.text((1146, 410), "高频：电感最小，贴着信号下方", font=font(22), fill=INK)
    d.text((1146, 476), "四个常见切断动作", font=font(23, True), fill=RED)
    for i, line in enumerate(["地平面开长槽", "数字/模拟地单点连接", "留下细长的脖子", "过孔密到切成网格"]):
        d.text((1146, 516 + i * 34), f"· {line}", font=font(21), fill=INK)
    d.text((1146, 690), "环路越大：辐射、接收、串扰都增加", font=font(21), fill=RED)

    d.rounded_rectangle((120, 790, 1800, 950), radius=18, fill=(232, 220, 196))
    d.text((146, 808), "两层都铺 GND，不等于参考面连续；缝合过孔只能连接实际存在的铜。", font=font(25, True), fill=RED)
    d.text((146, 858), "断开的铜带不会因为多了几个过孔就变成连续平面；看信号正下方有没有完整返回路径。", font=font(22), fill=INK)
    out = ART / "return.png"
    img.save(out)
    return out


def draw_width() -> Path:
    img, d = draw_base("参考面要留多宽：3h 与 3w", "第 8 章 · 两个可测量的估算")
    # left: 3h cross section + table
    d.rounded_rectangle((120, 300, 940, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((146, 320), "信号线两侧各留 ≥ 3 倍介质厚度", font=font(26, True), fill=ORANGE)
    d.rectangle((170, 440, 890, 470), fill=(214, 230, 210), outline=GREEN, width=3)
    d.line((500, 390, 500, 440), fill=ORANGE, width=10)
    d.text((420, 360), "信号", font=font(20), fill=ORANGE)
    d.line((500, 470, 500, 530), fill=MUTED, width=3)
    d.text((516, 480), "h", font=font(22, True), fill=MUTED)
    for x0, x1, label in [(170, 400, "3h"), (600, 830, "3h")]:
        d.line((x0, 560, x1, 560), fill=GREEN, width=5)
        d.text(((x0 + x1) // 2 - 14, 570), label, font=font(22, True), fill=GREEN)
    rows = [("1.6 mm 两层板", "h ≈ 1.5 mm", "两侧各 ≈ 4.5 mm"),
            ("四层板内层", "h ≈ 0.2 mm", "两侧各 ≈ 0.6 mm")]
    for i, (stack, h, need) in enumerate(rows):
        y = 620 + i * 62
        d.text((146, y), stack, font=font(21, True), fill=INK)
        d.text((430, y), h, font=font(21), fill=MUTED)
        d.text((640, y), need, font=font(21, True), fill=GREEN)
    d.text((146, 726), "两层板 h 大，参考面反而更容易被切窄。", font=font(20), fill=RED)

    # right: 3w coupling
    d.rounded_rectangle((1000, 300, 1800, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((1026, 320), "相邻线间距：3w 的收益最大", font=font(25, True), fill=ORANGE)
    d.line((1060, 620, 1740, 620), fill=MUTED, width=3)
    d.line((1060, 620, 1060, 400), fill=MUTED, width=3)
    d.text((1060, 640), "间距 / 线宽", font=font(20), fill=MUTED)
    pts = [(1060, 470), (1200, 540), (1450, 585), (1700, 600)]
    d.line(pts, fill=ORANGE, width=6)
    for x, y, label in [(1060, 470, "1w"), (1200, 540, "2w"), (1450, 585, "3w"), (1700, 600, "更远")]:
        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=ORANGE)
        d.text((x - 16, y + 16), label, font=font(19), fill=INK)
    d.text((1060, 380), "耦合", font=font(19), fill=MUTED)
    d.text((1060, 660), "1w：> 10%    3w：约 1%", font=font(21, True), fill=INK)
    d.text((1060, 700), "3w 之外收益变小；包地前先拉间距。", font=font(20), fill=MUTED)

    d.rounded_rectangle((120, 790, 1800, 950), radius=18, fill=(232, 220, 196))
    d.text((146, 808), "本板 6 mm 缺口就吃掉一侧 4.5 mm 裕量：量缺口，也量剩余铜宽。", font=font(24), fill=RED)
    d.text((146, 858), "3h、3w 是量级估算，不是合格证；实际偏差取决于线宽、铜厚与叠层。", font=font(22), fill=INK)
    out = ART / "width.png"
    img.save(out)
    return out


def draw_antenna() -> Path:
    img, d = draw_base("天线净空与 EMC：先问适不适用", "第 8 章 · 本板没有射频模块")
    # left: module at board edge with keepout
    d.rounded_rectangle((120, 300, 940, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((146, 320), "2.4G 模块：天线区域下方所有层禁铜", font=font(25, True), fill=ORANGE)
    d.rectangle((170, 370, 780, 700), fill=(236, 226, 205), outline=(200, 185, 159), width=3)
    d.text((186, 382), "PCB", font=font(19), fill=MUTED)
    d.rectangle((240, 430, 520, 620), fill=(214, 230, 210), outline=GREEN, width=4)
    d.text((270, 452), "模块", font=font(24, True), fill=GREEN)
    d.text((270, 492), "地引脚多过孔", font=font(19), fill=INK)
    d.rectangle((520, 500, 700, 540), fill=ORANGE)
    d.text((532, 508), "天线", font=font(20, True), fill=PAPER)
    # keepout dashed
    for x in range(520, 780, 26):
        d.line((x, 360, min(x + 13, 780), 360), fill=RED, width=4)
        d.line((x, 710, min(x + 13, 710), 710), fill=RED, width=4)
    for y in range(360, 710, 26):
        d.line((780, y, 780, min(y + 13, 710)), fill=RED, width=4)
    d.text((548, 620), "禁铜区", font=font(24, True), fill=RED)
    d.text((548, 660), "前方不放电池/金属/螺丝", font=font(18), fill=RED)
    d.text((186, 646), "板边", font=font(19), fill=MUTED)

    # right: EMC chain + applicability
    d.rounded_rectangle((1000, 300, 1800, 760), radius=18, outline=(200, 185, 159), width=3)
    d.text((1026, 320), "EMC：源 → 路径 → 受体", font=font(25, True), fill=ORANGE)
    chain = [("源", 1040), ("路径", 1280), ("受体", 1520)]
    for name, x in chain:
        d.rounded_rectangle((x, 372, x + 190, 450), radius=14, outline=GREEN if name == "路径" else (200, 185, 159), width=4 if name == "路径" else 2)
        d.text((x + 66, 392), name, font=font(26, True), fill=GREEN if name == "路径" else INK)
    d.text((1240, 458), "PCB 可控", font=font(18, True), fill=GREEN)
    d.text((1026, 500), "本板适用", font=font(23, True), fill=GREEN)
    d.text((1026, 540), "· 完整地平面 + 缝合过孔", font=font(20), fill=INK)
    d.text((1026, 600), "按接口评估", font=font(23, True), fill=RED)
    d.text((1026, 640), "· 无数据线：不照搬数据线共模", font=font(19), fill=MUTED)
    d.text((1026, 674), "· VBUS/CC：ESD、浪涌按风险评估", font=font(19), fill=MUTED)
    d.text((1026, 716), "不要照单添加；先问噪声从哪条线出去。", font=font(19), fill=ORANGE)

    d.rounded_rectangle((120, 790, 1800, 950), radius=18, fill=(232, 220, 196))
    d.text((146, 808), "本板无射频模块：不要为了“留净空”凭空挖掉地平面。", font=font(25, True), fill=RED)
    d.text((146, 858), "天线尺寸以模块数据手册为准；放板中央、下方铺满 GND，是最常见的“能通电但不通信”。", font=font(22), fill=INK)
    out = ART / "antenna.png"
    img.save(out)
    return out


def draw_check() -> Path:
    img, d = draw_base("铺铜后的检查清单", "第 8 章 · DRC 零错误只是起点")
    checks = [
        ("GND 焊盘与最小岛", "每个 GND 焊盘都连到铺铜\n没有小于最小岛的孤立铜", GREEN),
        ("缝合过孔", "两端都落在同网络填充铜上\n不只看网络名", ORANGE),
        ("参考面 3h", "PB3/PB4/RESET/ISP 正下方连续\n可疑断口量剩余铜宽", ORANGE),
        ("间距 3w", "相邻线按三倍线宽评估\n达不到就逐对看串扰", GREEN),
    ]
    for i, (name, rule, accent) in enumerate(checks):
        x = 120 + (i % 2) * 860
        y = 300 + (i // 2) * 200
        d.rounded_rectangle((x, y, x + 800, y + 165), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 28, y + 22), name, font=font(34, True), fill=accent)
        for j, line in enumerate(rule.split("\n")):
            d.text((x + 28, y + 78 + j * 36), line, font=font(24), fill=INK)
    d.rounded_rectangle((120, 730, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 754), "本板路径：先按 B 填充，再逐层看", font=font(30, True), fill=ORANGE)
    d.text((150, 802), "PB3、PB4、RESET、ISP 正下方 GND 是否连续；测试点与调试口不能被铺铜短路。", font=font(24), fill=INK)
    d.text((150, 860), "DRC 零错误 ≠ 回流正确；下一章：DRC 与可制造性，把工厂能力写进规则。", font=font(24, True), fill=GREEN)
    out = ART / "check.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 8 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "铺铜与电磁兼容", font=font(104, True), fill=INK)
    d.text((120, 630), "先给回流一条路", font=font(56), fill=MUTED)
    d.text((120, 760), "连接方式 · 缝合过孔 · 3h 与 3w · 天线净空", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 8 章 · 铺铜与电磁兼容", font=font(30), fill=ORANGE)
    d.text((108, 300), "先给回流一条路", font=font(96, True), fill=INK)
    d.text((120, 470), "铺铜为回流，过孔看两端，参考面要连续", font=font(34), fill=MUTED)
    d.text((120, 650), "下一章：DRC 与可制造性", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "把工厂能力写进规则，每条违规对应到对象和数值。", font=font(30), fill=MUTED)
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
        r"GND|DRC|EMC|PCB|F\.Cu|B\.Cu|PB3|PB4|RESET|ISP|Net|Unconnected Items|TVS|USB|2\.4G|FR4|3h|3w",
        "&H0953B4", text,
    )
    text = paint(r"不要|不能|失败|切断|绕远|孤立|无网络|短路|不等于|不是|禁铜|警告", "&H2020C8", text)
    text = paint(r"连续|实心|同网络|零错误|适用|人工确认|先拉间距|完整", "&H2E7D32", text)
    text = re.sub(r"(4\.5 毫米|0\.6 毫米|1\.5 毫米|0\.2 毫米|6 毫米|三到五毫米|三倍|1%|10%|3–5 mm)",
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
        ("pour", ["c01", "c02", "c03", "c04"]),
        ("stitch", ["c06", "c07", "c08", "c09", "c10", "c11"]),
        ("return", ["c12", "c13", "c14", "c15"]),
        ("width", ["c17", "c18", "c20"]),
        ("antenna", ["c21", "c22", "c24", "c24b"]),
        ("check", ["c25", "c26", "c27", "c28", "c29"]),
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
    draw_pour()
    draw_stitch()
    draw_return()
    draw_width()
    draw_antenna()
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
