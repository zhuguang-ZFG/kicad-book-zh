#!/usr/bin/env python3
"""Build the chapter 2 overview episode: 原理图第一笔.

Visual language matches chapter 1: warm paper, orange accents, burned-in
keyword captions, original synthesized BGM, 2.5 s title card.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tmp" / "ch02"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch02-whiteboard-final.mp4"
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
    ("c01", "net", "原理图的核心不是画线，而是定义网络：哪些引脚电气上连在一起。"),
    ("c02", "net", "动手前先列网络表，回答每个网络从哪来、到哪去、为什么需要。"),
    ("c03", "symbol", "一个符号有五个部分：参考号、值、封装字段、引脚和图形。"),
    ("c04", "symbol", "引脚电气类型决定 ERC 能检查什么，不能为了省事全设成被动。"),
    ("c05", "connect", "三种连接方式：导线直连、同名网络标签、电源符号全局连接。"),
    ("c06", "connect", "导线交叉没有结点就不相连；同名标签相连，名字就是网络名。"),
    ("c07", "power", "USB-C 受电先看 CC1、CC2，各接 5.1k 下拉到地，告诉充电器我是受电设备。"),
    ("c08", "power", "VBUS 经过保险丝进入正 5 伏，再进 LDO 输出正 3 点 3 伏，电源路径要先画通。"),
    ("c09", "mcu", "ATtiny85 最小系统三件事：VCC 和地接好、RESET 上拉、100 纳法去耦。"),
    ("c10", "mcu", "第一版可用内部振荡器；LED、按键、ISP 属于外设，最小系统跑通再加。"),
    ("c11", "check", "ISP 的 VCC 是目标板电压检测，3.3 伏目标板不能直接接 5 伏逻辑编程器。"),
    ("c12", "check", "画完先跑 ERC 查未连接引脚；下一章把电气意图交给机器检查。"),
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


def draw_net() -> Path:
    img, d = draw_base("先定网络，再画线", "第 2 章 · 原理图第一笔")
    rows = [
        ("VBUS", "USB-C VBUS / 保险丝输入", "USB 原始 5 V"),
        ("+5V", "保险丝输出 / LDO 输入", "受保护 5 V"),
        ("+3V3", "LDO 输出 / MCU VCC", "稳压 3.3 V"),
        ("GND", "USB / LDO / MCU / LED", "公共参考地"),
        ("LED", "PB3 / 限流电阻", "PWM 呼吸灯"),
        ("RESET", "PB5 / 10k 上拉 / 按键", "复位"),
    ]
    d.rounded_rectangle((120, 270, 1800, 340), radius=12, fill=(232, 220, 196))
    for i, h in enumerate(("网络", "连接对象", "说明")):
        d.text((150 + i * 540, 286), h, font=font(28, True), fill=INK)
    for r, (net, conn, note) in enumerate(rows):
        y = 355 + r * 95
        fill = (250, 242, 228) if r % 2 == 0 else None
        if fill:
            d.rounded_rectangle((120, y - 8, 1800, y + 72), radius=10, fill=fill)
        d.text((150, y), net, font=font(30, True), fill=ORANGE)
        d.text((690, y), conn, font=font(25), fill=INK)
        d.text((1230, y), note, font=font(25), fill=MUTED)
    d.text((120, 960), "每个网络都要能回答：从哪来、到哪去、为什么需要它。", font=font(26), fill=MUTED)
    out = ART / "net.png"
    img.save(out)
    return out


def draw_symbol() -> Path:
    img, d = draw_base("看懂符号的五个部分", "第 2 章 · 符号不是装饰")
    # symbol body
    d.rounded_rectangle((180, 330, 640, 760), radius=18, outline=INK, width=4)
    d.text((330, 360), "U1", font=font(34, True), fill=ORANGE)
    d.text((280, 410), "ATtiny85-20SU", font=font(28, True), fill=INK)
    pins_left = [("1", "PB5/RESET"), ("2", "PB3"), ("3", "PB4"), ("4", "GND")]
    pins_right = [("8", "VCC"), ("7", "PB2/SCK"), ("6", "PB1/MISO"), ("5", "PB0/MOSI")]
    for i, (n, name) in enumerate(pins_left):
        y = 470 + i * 65
        d.line((120, y, 180, y), fill=INK, width=3)
        d.text((190, y - 18), n, font=font(22), fill=MUTED)
        d.text((230, y - 18), name, font=font(22), fill=INK)
    for i, (n, name) in enumerate(pins_right):
        y = 470 + i * 65
        d.line((640, y, 700, y), fill=INK, width=3)
        d.text((600, y - 18), n, font=font(22), fill=MUTED)
        d.text((430, y - 18), name, font=font(22), fill=INK)
    items = [
        ("参考号", "U1 / R1 / C1", "PCB 与 BOM 对账"),
        ("值", "ATtiny85 / 10k / 100n", "决定买什么"),
        ("封装字段", "Footprint", "对应哪个焊盘图形"),
        ("引脚", "编号 / 名称 / 电气类型", "与封装的契约"),
        ("图形", "Body", "只影响可读性"),
    ]
    for i, (name, role, desc) in enumerate(items):
        y = 320 + i * 115
        d.rounded_rectangle((820, y, 1760, y + 92), radius=16, outline=(200, 185, 159), width=2)
        d.text((850, y + 12), name, font=font(30, True), fill=ORANGE)
        d.text((1020, y + 14), role, font=font(26, True), fill=INK)
        d.text((1360, y + 18), desc, font=font(23), fill=MUTED)
    d.text((120, 960), "电气类型准确，ERC 才能帮你检查；全设 passive 等于关掉检查。", font=font(26), fill=RED)
    out = ART / "symbol.png"
    img.save(out)
    return out


def draw_connect() -> Path:
    img, d = draw_base("三种连接方式", "第 2 章 · 线、标签、电源符号")
    cols = [
        ("导线", "同一页短连接", "端点落在引脚/线端\n交叉无结点 = 不连接", GREEN),
        ("网络标签", "按名字连接", "同名标签同网络\n名字进入 PCB / DRC", ORANGE),
        ("电源符号", "全局电源网络", "VCC / GND / +3V3\n全工程同名相连", INK),
    ]
    for i, (name, role, desc, accent) in enumerate(cols):
        x = 120 + i * 590
        card(d, (x, 320, 540, 360), name, role, desc, accent=accent)
    # little diagrams
    # wire
    d.line((190, 760, 360, 760), fill=INK, width=5)
    d.line((360, 760, 360, 860), fill=INK, width=5)
    d.ellipse((352, 752, 368, 768), fill=INK)
    d.text((190, 870), "结点才连接", font=font(22), fill=MUTED)
    # label
    d.line((760, 760, 900, 760), fill=INK, width=5)
    d.text((905, 742), "LED", font=font(28, True), fill=ORANGE)
    d.line((760, 840, 900, 840), fill=INK, width=5)
    d.text((905, 822), "LED", font=font(28, True), fill=ORANGE)
    d.text((760, 870), "同名 = 同网络", font=font(22), fill=MUTED)
    # power
    d.line((1380, 820, 1380, 760), fill=INK, width=4)
    d.line((1345, 760, 1415, 760), fill=INK, width=4)
    d.text((1355, 725), "+3V3", font=font(26, True), fill=ORANGE)
    d.line((1500, 820, 1500, 760), fill=INK, width=4)
    d.line((1465, 760, 1535, 760), fill=INK, width=4)
    d.text((1475, 725), "+3V3", font=font(26, True), fill=ORANGE)
    d.text((1360, 870), "全局同名相连", font=font(22), fill=MUTED)
    out = ART / "connect.png"
    img.save(out)
    return out


def draw_power() -> Path:
    img, d = draw_base("USB-C 供电入口：先把电源链画通", "第 2 章 · 先电源，后信号")
    # chain
    boxes = [
        ("USB-C", "VBUS\nGND\nCC1 CC2"),
        ("保险丝", "VBUS → +5V\n异常保护"),
        ("LDO", "+5V → +3V3\n1uF / 100nF"),
        ("MCU", "VCC=+3V3\nGND"),
    ]
    for i, (name, desc) in enumerate(boxes):
        x = 120 + i * 430
        d.rounded_rectangle((x, 360, x + 340, 620), radius=20, outline=(200, 185, 159), width=3)
        d.text((x + 24, 385), name, font=font(36, True), fill=ORANGE)
        for j, line in enumerate(desc.split("\n")):
            d.text((x + 24, 455 + j * 44), line, font=font(26), fill=INK if j == 0 else MUTED)
        if i < len(boxes) - 1:
            d.line((x + 340, 490, x + 430, 490), fill=ORANGE, width=6)
            d.polygon([(x + 430, 490), (x + 414, 480), (x + 414, 500)], fill=ORANGE)
    warn = [
        "CC1 / CC2 各接 5.1k 下拉到 GND，否则部分充电器不输出 5V。",
        "D+ / D- 本板不传数据，放 No Connect，不悬空也不乱接。",
    ]
    d.rounded_rectangle((120, 700, 1800, 900), radius=18, outline=RED, width=3)
    d.text((150, 730), "易漏点", font=font(30, True), fill=RED)
    for i, w in enumerate(warn):
        d.text((150, 785 + i * 46), f"• {w}", font=font(26), fill=INK)
    out = ART / "power.png"
    img.save(out)
    return out


def draw_mcu() -> Path:
    img, d = draw_base("MCU 最小系统：先让芯片活过来", "第 2 章 · 电源、复位、时钟")
    items = [
        ("电源", "VCC 接 +3V3\nGND 接地\n100nF 去耦", GREEN),
        ("复位", "RESET 上拉 10k\n按键按下拉低", ORANGE),
        ("时钟", "第一版用内部 RC\n精确时序再加晶振", MUTED),
    ]
    for i, (name, desc, accent) in enumerate(items):
        x = 120 + i * 590
        card(d, (x, 320, 540, 300), name, desc, "", accent=accent)
    d.rounded_rectangle((120, 680, 1800, 920), radius=18, outline=(200, 185, 159), width=3)
    d.text((150, 710), "外设后加", font=font(30, True), fill=ORANGE)
    d.text((150, 770), "LED：PB3 串 330Ω 到 GND，先保证安全电流。", font=font(26), fill=INK)
    d.text((150, 820), "按键：PB4 到 GND，内部或外部上拉，按下为低。", font=font(26), fill=INK)
    d.text((150, 870), "ISP：2×3 排针，MISO/VCC/SCK/MOSI/RESET/GND 对号入座。", font=font(26), fill=INK)
    out = ART / "mcu.png"
    img.save(out)
    return out


def draw_check() -> Path:
    img, d = draw_base("画完就检查：ERC 与 3.3V 逻辑", "第 2 章 · 让错误尽早暴露")
    d.rounded_rectangle((120, 320, 940, 820), radius=22, outline=RED, width=4)
    d.text((160, 355), "ISP 电平警告", font=font(38, True), fill=RED)
    lines = [
        "ISP VCC = 目标板电源检测",
        "本板目标板是 3.3V",
        "5V 编程器逻辑不能直连",
        "先配 3.3V 或加电平转换",
    ]
    for i, line in enumerate(lines):
        d.text((160, 440 + i * 72), f"• {line}", font=font(30), fill=INK)
    d.text((160, 750), "串二极管不等于电平安全", font=font(28, True), fill=RED)

    d.rounded_rectangle((1020, 320, 1800, 820), radius=22, outline=(200, 185, 159), width=3)
    d.text((1060, 355), "ERC 最低习惯", font=font(38, True), fill=ORANGE)
    checks = [
        "参考号连续，无 R? / U?",
        "值写实际值，不写“电阻”",
        "电源/复位/去耦不悬空",
        "未连接引脚先跑 ERC 定位",
    ]
    for i, line in enumerate(checks):
        y = 440 + i * 72
        d.text((1060, y), "✓", font=font(30, True), fill=GREEN)
        d.text((1105, y), line, font=font(30), fill=INK)
    d.text((120, 900), "下一章：第一次完整 ERC，把层次图和电气意图交给机器检查。", font=font(28), fill=MUTED)
    out = ART / "check.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 2 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "原理图第一笔", font=font(132, True), fill=INK)
    d.text((120, 630), "符号、导线与网络标签", font=font(56), fill=MUTED)
    d.text((120, 760), "网络 · 连接 · 电源 · 最小系统 · ERC", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 2 章 · 原理图第一笔", font=font(30), fill=ORANGE)
    d.text((108, 300), "先让最小系统活过来", font=font(96, True), fill=INK)
    d.text((120, 470), "网络先行 · 三种连接 · 电源入口 · MCU 最小系统", font=font(36), fill=MUTED)
    d.text((120, 650), "下一章：让原理图可检查", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "运行第一次完整 ERC，处理层次图和设计意图。", font=font(30), fill=MUTED)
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

    text = paint(r"网络|参考号|值|封装字段|引脚|图形|导线|网络标签|电源符号|ERC|VBUS|\+5V|\+3V3|GND|RESET|ISP|VCC", "&H0953B4", text)
    text = paint(r"5 伏逻辑|不能直接接|不等于电平安全|未连接|危险|错误", "&H2020C8", text)
    text = paint(r"先画通|活过来|检查|最小系统|对号入座", "&H2E7D32", text)
    text = re.sub(r"(CC1|CC2|5\.1k|100 纳法|10k|330Ω|PB3|PB4|PB5|ATtiny85)",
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
        ("net", ["c01", "c02"]),
        ("symbol", ["c03", "c04"]),
        ("connect", ["c05", "c06"]),
        ("power", ["c07", "c08"]),
        ("mcu", ["c09", "c10"]),
        ("check", ["c11", "c12"]),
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
    import json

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
    parser.add_argument("--skip-audio", action="store_true", help="reuse existing narration.wav/cues.json logic not implemented; for dev")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    ART.mkdir(parents=True, exist_ok=True)
    draw_title()
    draw_net()
    draw_symbol()
    draw_connect()
    draw_power()
    draw_mcu()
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
            "-preset", "medium", "-crf", "18", "-r", "30", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(OUT),
        ])
        print(f"OUTPUT={OUT}")


if __name__ == "__main__":
    main()
