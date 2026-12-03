#!/usr/bin/env python3
"""Build the chapter 6 overview episode: 布局.

Visual language matches chapters 4-5: warm paper, orange accents, burned-in
keyword captions, original synthesized BGM, 2.5 s title card.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tmp" / "ch06"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch06-whiteboard-final.mp4"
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
    ("c01", "order", "布局先满足约束，再谈整齐：机械、电气、热、制造、测试、维修，六类约束都要有位置理由。"),
    ("c02", "mechanical", "先放不能动的：USB-C、安装孔、连接器和需要伸出板边的器件；锁定位置，再按外壳开孔复核。"),
    ("c03", "power", "电源从入口走直线：VBUS 经保险丝到 +5V，再进 LDO 到 +3V3；输入输出电容紧贴引脚，浪涌在入口拦住。"),
    ("c04", "power", "核心器件靠近主要外设；本项目主要接口是 USB，MCU 靠近入口，复位线短，去耦按供电脚分组布置。"),
    ("c05", "decouple", "去耦电容的位置比容值更常被低估；100 nF 靠近供电脚，地端用短而宽的走线或过孔接地。"),
    ("c06", "decouple", "大容量储能电容放电源入口，不必紧贴每个引脚；不要套“一脚一颗”或“一颗管所有脚”的口诀。"),
    ("c07", "thermal", "LDO 热设计先算耗散：P 等于输入功率减输出功率；Iq 的定义和 θJA 的测试板条件都要按数据手册。"),
    ("c08", "thermal", "300 mA 扩展负载约 0.51 W；40°C 环境、125°C 结温下要求 θJA 不超过 167°C/W，不通过就扩铜或改 DC-DC。"),
    ("c09", "check", "3D 视图只对已关联且尺寸正确的模型有效；外壳开孔、器件高度和螺钉柱要用机械 CAD 或图纸核对。"),
    ("c10", "check", "验收时逐项看：连接器与板边对齐、去耦回路短、复位远离噪声、热余量算过，每个器件都能说出位置理由。"),
    ("c11", "check", "本项目基线：CC1 和 CC2 各用 5.1 kΩ 下拉到地并靠近 J1；D 正 D 负不布线，不放天线。"),
    ("c12", "check", "下一章开始布线：先定电源路径和参考平面，再处理普通信号；高速与差分规则只在需要时启用。"),
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(BOLD if bold else REG), size)


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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
    img, d = draw_base("布局五步：先约束，后优化", "第 6 章 · 能布通只是最低要求")
    steps = [
        ("1", "机械件与连接器", "USB-C、安装孔、外壳卡扣\n先锁位置", RED),
        ("2", "电源与保护", "VBUS → 保险丝 → LDO\n电流走直线", ORANGE),
        ("3", "核心器件", "MCU、复位、去耦\n靠近主要外设", ORANGE),
        ("4", "外设与接口", "LED、按键、调试口\n按人怎么用", GREEN),
        ("5", "测试点与工艺", "电源/地/关键信号\n基准点与工艺边", GREEN),
    ]
    for i, (no, name, desc, accent) in enumerate(steps):
        x = 120 + i * 348
        d.rounded_rectangle((x, 310, x + 310, 690), radius=20, outline=(200, 185, 159), width=3)
        d.ellipse((x + 24, 334, x + 80, 390), outline=accent, width=4)
        d.text((x + 42, 345), no, font=font(30, True), fill=accent)
        d.text((x + 24, 418), name, font=font(28, True), fill=accent)
        for j, line in enumerate(desc.split("\n")):
            d.text((x + 24, 492 + j * 36), line, font=font(23), fill=INK)
        if i < 4:
            d.line((x + 310, 500, x + 348, 500), fill=MUTED, width=4)
            d.polygon([(x + 348, 500), (x + 336, 492), (x + 336, 508)], fill=MUTED)

    d.rounded_rectangle((120, 780, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 812), "六类约束：机械、电气、热、制造、可测试、可维修", font=font(32, True), fill=ORANGE)
    d.text((150, 872), "布通了但去耦很远、回流绕圈、测试点被挡住，仍然是失败的设计。", font=font(27), fill=INK)
    out = ART / "order.png"
    img.save(out)
    return out


def draw_mechanical() -> Path:
    img, d = draw_base("先放不能动的：机械件与连接器", "第 6 章 · 第一步先锁位置")
    bx, by, bw, bh = 150, 310, 720, 500
    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=32, outline=ORANGE, width=8)
    for hx, hy in [(bx + 56, by + 56), (bx + bw - 56, by + 56), (bx + 56, by + bh - 56), (bx + bw - 56, by + bh - 56)]:
        d.ellipse((hx - 22, hy - 22, hx + 22, hy + 22), outline=INK, width=4)
        d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), outline=INK, width=2)
    # USB-C connector on the left edge
    d.rounded_rectangle((bx - 30, by + 190, bx + 64, by + 310), radius=12, fill=(210, 190, 160), outline=INK, width=4)
    d.text((bx + 84, by + 226), "USB-C J1", font=font(26, True), fill=INK)
    d.text((bx + 84, by + 264), "插口朝外、贴板边", font=font(22), fill=MUTED)
    d.text((bx + 220, by + 80), "安装孔 / 定位柱", font=font(24, True), fill=MUTED)
    d.text((bx + 230, by + 430), "先锁定，再摆其他器件", font=font(24, True), fill=GREEN)

    items = [
        ("USB-C", "机械约束", "伸出板边，外壳开孔对齐", RED),
        ("安装孔", "不能动", "与螺丝柱、垫圈空间一起核对", ORANGE),
        ("连接器", "先锁后放", "排针/端子插头不挡器件", GREEN),
    ]
    for i, (name, role, desc, accent) in enumerate(items):
        card(d, (1010, 300 + i * 210, 790, 175), name, role, desc, accent=accent)
    d.text((120, 900), "如果连接器与板边冲突，先改板框，不要硬塞。", font=font(26), fill=RED)
    out = ART / "mechanical.png"
    img.save(out)
    return out


def draw_power() -> Path:
    img, d = draw_base("电源入口：让电流走直线", "第 6 章 · 第二步电源与保护")
    chain = [
        ("USB-C", "VBUS", ORANGE),
        ("保险丝", "+5V", RED),
        ("LDO", "+3V3", ORANGE),
        ("负载", "MCU/LED", GREEN),
    ]
    for i, (name, sub, accent) in enumerate(chain):
        x = 120 + i * 430
        d.rounded_rectangle((x, 360, x + 330, 520), radius=18, outline=accent, width=4)
        d.text((x + 26, 382), name, font=font(34, True), fill=accent)
        d.text((x + 26, 440), sub, font=font(24), fill=MUTED)
        if i < 3:
            d.line((x + 330, 440, x + 430, 440), fill=MUTED, width=5)
            d.polygon([(x + 430, 440), (x + 414, 430), (x + 414, 450)], fill=MUTED)

    d.rounded_rectangle((120, 590, 1800, 720), radius=16, fill=(232, 220, 196))
    d.text((150, 616), "入口三件事", font=font(30, True), fill=ORANGE)
    d.text((150, 664), "保险丝/TVS 靠近连接器；LDO 输入输出电容紧贴引脚；浪涌在入口拦住，不往芯片里送。", font=font(25), fill=INK)

    cards = [
        ("核心位置", "由主要外设决定", "本项目主要接口是 USB，MCU 靠近入口", GREEN),
        ("复位", "小信号要短", "复位线短，复位电容靠近引脚", ORANGE),
        ("去耦", "按供电脚分组", "不要套“一脚一颗”的口诀", ORANGE),
    ]
    for i, (name, role, desc, accent) in enumerate(cards):
        card(d, (120 + i * 570, 780, 530, 190), name, role, desc, accent=accent)
    out = ART / "power.png"
    img.save(out)
    return out


def draw_decouple() -> Path:
    img, d = draw_base("去耦电容：位置比容值更常被低估", "第 6 章 · 回路越小，寄生电感越低")
    # near layout
    d.rounded_rectangle((120, 300, 900, 690), radius=20, outline=(200, 185, 159), width=3)
    d.text((150, 325), "靠近供电脚", font=font(32, True), fill=GREEN)
    d.rounded_rectangle((190, 400, 500, 560), radius=12, fill=(232, 220, 196), outline=INK, width=3)
    d.text((245, 455), "MCU", font=font(34, True), fill=INK)
    d.ellipse((620, 430, 700, 510), outline=GREEN, width=5)
    d.text((630, 520), "100 nF", font=font(22, True), fill=GREEN)
    d.line((500, 466, 620, 466), fill=GREEN, width=8)
    d.line((660, 510, 660, 560), fill=GREEN, width=8)
    d.text((540, 600), "短而宽的地回路", font=font(24, True), fill=GREEN)

    # far layout
    d.rounded_rectangle((980, 300, 1800, 690), radius=20, outline=(200, 185, 159), width=3)
    d.text((1010, 325), "放到板子另一侧", font=font(32, True), fill=RED)
    d.rounded_rectangle((1040, 400, 1320, 560), radius=12, fill=(232, 220, 196), outline=INK, width=3)
    d.text((1090, 455), "MCU", font=font(34, True), fill=INK)
    d.ellipse((1550, 430, 1630, 510), outline=RED, width=5)
    d.text((1556, 520), "100 nF", font=font(22, True), fill=RED)
    d.line((1320, 466, 1550, 466), fill=RED, width=5)
    d.text((1370, 600), "长走线 = 串了一个电感", font=font(24, True), fill=RED)

    d.rounded_rectangle((120, 760, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 792), "两条实操规则", font=font(30, True), fill=ORANGE)
    d.text((150, 844), "100 nF 靠近供电脚，地端用短而宽的走线/过孔接地；大容量 1–10 µF 放电源入口。", font=font(26), fill=INK)
    d.text((150, 894), "数量与接法按数据手册和供电脚分组核对，不套口诀。", font=font(26), fill=MUTED)
    out = ART / "decouple.png"
    img.save(out)
    return out


def draw_thermal() -> Path:
    img, d = draw_base("LDO 热设计：先算耗散，再看热阻", "第 6 章 · 额定电流不等于热安全")
    d.rounded_rectangle((120, 300, 940, 700), radius=18, fill=(36, 40, 36))
    d.text((150, 326), "P_LDO = Vin × Iin − Vout × Iload", font=font(26, True), fill=(255, 180, 120))
    lines = [
        "= (Vin − Vout) × Iload + Vin × Iq",
        "= 1.7 V × 4.5 mA + 5 V × Iq",
        "≈ 7.65 mW + 5 V × Iq",
        "",
        "300 mA 扩展：",
        "P ≈ 0.51 W + 5 V × Iq",
        "θJA ≤ (125 − 40) / 0.51",
        "    ≈ 167 °C/W",
    ]
    for i, line in enumerate(lines):
        color = (210, 210, 210)
        if "300 mA" in line or "θJA" in line:
            color = (140, 220, 140)
        if "≈ 167" in line:
            color = (255, 210, 120)
        d.text((160, 390 + i * 38), line, font=font(23), fill=color)

    items = [
        ("Iq 定义", "按数据手册", "不同定义就不能直接套公式", ORANGE),
        ("θJA 条件", "对应测试板", "铜面积、气流不同，结果会变", ORANGE),
        ("不通过", "下一步", "扩铜、降负载/压差、改 DC-DC", RED),
    ]
    for i, (name, role, desc, accent) in enumerate(items):
        card(d, (1000, 300 + i * 210, 800, 175), name, role, desc, accent=accent)
    d.text((120, 780), "40°C 环境、125°C 结温只是本算例假设；换成实际数据手册条件再算。", font=font(26), fill=MUTED)
    d.text((120, 840), "低 Iq 型号总耗散约 8 mW；32.7 mW 是 Iq=5 mA 的算术对比例，不是器件典型值。", font=font(24), fill=MUTED)
    out = ART / "thermal.png"
    img.save(out)
    return out


def draw_check() -> Path:
    img, d = draw_base("验收：每个位置都要有理由", "第 6 章 · 布局的最后检查")
    checks = [
        ("连接器对齐", "USB-C 伸出板边\n外壳开孔与机械图一致", GREEN),
        ("去耦回路短", "100 nF 靠近供电脚\n地端短而宽", GREEN),
        ("复位/晶振", "复位线短、远离噪声\n本项目基线不放晶振", ORANGE),
        ("热余量算过", "按 Iq 定义与 θJA 条件\n不拿额定电流当热证明", ORANGE),
    ]
    for i, (name, rule, accent) in enumerate(checks):
        x = 120 + (i % 2) * 860
        y = 300 + (i // 2) * 200
        d.rounded_rectangle((x, y, x + 800, y + 165), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 28, y + 22), name, font=font(36, True), fill=accent)
        for j, line in enumerate(rule.split("\n")):
            d.text((x + 28, y + 74 + j * 36), line, font=font(25), fill=INK)
    d.rounded_rectangle((120, 730, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 760), "本项目基线", font=font(30, True), fill=ORANGE)
    d.text((150, 810), "CC1/CC2 各 5.1 kΩ 下拉到地并靠近 J1；D 正 D 负不布线、不放天线；3D 只对有准确模型的器件有效。", font=font(25), fill=INK)
    d.text((150, 866), "下一章：布线——先电源路径与参考平面，再普通信号和可选高速规则。", font=font(25, True), fill=GREEN)
    out = ART / "check.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 6 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "布局", font=font(122, True), fill=INK)
    d.text((120, 630), "先放什么，后放什么", font=font(56), fill=MUTED)
    d.text((120, 760), "机械 · 电源 · 核心 · 外设 · 测试", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 6 章 · 布局", font=font(30), fill=ORANGE)
    d.text((108, 300), "先约束，再优化", font=font(96, True), fill=INK)
    d.text((120, 470), "机械 → 电源 → 核心 → 外设 → 测试", font=font(36), fill=MUTED)
    d.text((120, 650), "下一章：布线", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "先定电源路径与参考平面，再处理普通信号和可选高速规则。", font=font(30), fill=MUTED)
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
            run(["edge-tts", "--voice", "zh-CN-YunyangNeural", "--rate=+3%",
                 "--text", text, "--write-media", str(mp3)])
            run(["ffmpeg", "-y", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(wav)])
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
        r"USB-C|VBUS|LDO|MCU|LED|CC1|CC2|J1|Edge\.Cuts|3D|θJA|Iq|DC-DC",
        "&H0953B4", text,
    )
    text = paint(r"不能|不要|失败|挡住|冲突|不通过|不是|不能省", "&H2020C8", text)
    text = paint(r"先放|靠近|短而宽|回路越小|每个位置都有理由|热余量", "&H2E7D32", text)
    text = re.sub(r"(100 nF|5\.1 kΩ|0\.51 W|167°C/W|40°C|125°C|300 mA|1\.6 mm|0\.20 mm|M2\.5)",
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
        ("order", ["c01"]),
        ("mechanical", ["c02"]),
        ("power", ["c03", "c04"]),
        ("decouple", ["c05", "c06"]),
        ("thermal", ["c07", "c08"]),
        ("check", ["c09", "c10", "c11", "c12"]),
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
    draw_mechanical()
    draw_power()
    draw_decouple()
    draw_thermal()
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
