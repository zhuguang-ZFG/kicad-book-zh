#!/usr/bin/env python3
"""Build the chapter 3 overview episode: 让原理图可检查.

Visual language matches chapter 1/2: warm paper, orange accents, burned-in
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
WORK = ROOT / ".tmp" / "ch03"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch03-whiteboard-final.mp4"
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
    ("c01", "erc", "ERC 检查电气规则，不等于电路一定正确，但能抓住大量低级错误。"),
    ("c02", "erc", "先看错误，再看警告：电源没驱动、引脚冲突、未连接，都要定位。"),
    ("c03", "pwr", "外部供电进来时，给未驱动的电源网络放 PWR_FLAG，告诉 ERC 电源存在。"),
    ("c04", "pwr", "PWR_FLAG 不是供电器件，不能代替导线；加完后要复跑 ERC。"),
    ("c05", "label", "局部标签只在当前页；层次标签跨父子页；全局标签跨整个工程。"),
    ("c06", "label", "普通电源符号是全局连接；子页独立电源域要用局部电源符号，避免误合并。"),
    ("c07", "hier", "层次图把大图拆成根图加子页，子页只暴露少量层次引脚。"),
    ("c08", "hier", "子页放层次标签后，回根图执行 Sync Sheet Pins，同步成子页引脚。"),
    ("c09", "loop", "ERC 处理循环：报告、定位、修正、复跑，直到只剩已解释的排除项。"),
    ("c10", "loop", "不要一键全排除；每条排除都要写理由，必要时加图面注释。"),
    ("c11", "intent", "No Connect 表达有意不接；跳线、变体、局部电源能写清设计意图。"),
    ("c12", "intent", "下一章把符号分配到封装：引脚号、焊盘号和 BOM 字段要同时核对。"),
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


def draw_erc() -> Path:
    img, d = draw_base("ERC 检查什么：电气规则，不是功能", "第 3 章 · 让原理图可检查")
    rows = [
        ("引脚冲突", "两个输出接一起", "电气争用", RED),
        ("未连接", "输入引脚悬空", "电平不确定", RED),
        ("电源引脚", "电源输入没驱动", "芯片不上电", RED),
        ("标签冲突", "同名标签类型不一致", "网络合并错误", ORANGE),
        ("层次引脚", "子页引脚与内部不匹配", "连接断开", ORANGE),
        ("总线", "总线成员未展开", "信号缺失", ORANGE),
    ]
    d.rounded_rectangle((120, 270, 1800, 340), radius=12, fill=(232, 220, 196))
    for i, h in enumerate(("检查类别", "典型问题", "后果")):
        d.text((150 + i * 540, 286), h, font=font(28, True), fill=INK)
    for r, (cat, issue, result, accent) in enumerate(rows):
        y = 355 + r * 95
        fill = (250, 242, 228) if r % 2 == 0 else None
        if fill:
            d.rounded_rectangle((120, y - 8, 1800, y + 72), radius=10, fill=fill)
        d.text((150, y), cat, font=font(30, True), fill=accent)
        d.text((690, y), issue, font=font(25), fill=INK)
        d.text((1230, y), result, font=font(25), fill=MUTED)
    d.text((120, 960), "ERC 能发现连错与漏接，但不能判断电路功能是否正确。", font=font(26), fill=MUTED)
    out = ART / "erc.png"
    img.save(out)
    return out


def draw_pwr() -> Path:
    img, d = draw_base("PWR_FLAG：告诉 ERC 外部电源存在", "第 3 章 · 电源驱动检查")
    # left: flow
    boxes = [("USB-C", "VBUS / GND\n无源引脚"), ("保险丝", "VBUS → +5V"), ("LDO", "+5V → +3V3\nPower output")]
    for i, (name, desc) in enumerate(boxes):
        x = 120 + i * 360
        d.rounded_rectangle((x, 360, x + 280, 560), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 24, 385), name, font=font(32, True), fill=ORANGE)
        for j, line in enumerate(desc.split("\n")):
            d.text((x + 24, 445 + j * 40), line, font=font(24), fill=INK if j == 0 else MUTED)
        if i < len(boxes) - 1:
            d.line((x + 280, 460, x + 360, 460), fill=ORANGE, width=5)
            d.polygon([(x + 360, 460), (x + 345, 452), (x + 345, 468)], fill=ORANGE)
    # PWR_FLAG marker
    d.line((420, 360, 420, 300), fill=GREEN, width=5)
    d.polygon([(420, 270), (405, 300), (435, 300)], outline=GREEN, fill=None)
    d.text((448, 275), "PWR_FLAG", font=font(28, True), fill=GREEN)
    d.text((448, 312), "放在未驱动 +5V", font=font(22), fill=MUTED)
    # right: rules
    d.rounded_rectangle((1180, 300, 1800, 820), radius=22, outline=(200, 185, 159), width=3)
    d.text((1220, 335), "使用规则", font=font(36, True), fill=ORANGE)
    rules = [
        ("✓", "外部电源入口按报告放", GREEN),
        ("✓", "加完后复跑 ERC", GREEN),
        ("✗", "不是供电器件", RED),
        ("✗", "不能代替导线", RED),
        ("✗", "不要掩盖真实未连接", RED),
    ]
    for i, (mark, text, color) in enumerate(rules):
        y = 420 + i * 72
        d.text((1220, y), mark, font=font(30, True), fill=color)
        d.text((1270, y), text, font=font(28), fill=INK)
    d.text((120, 900), "旗标只告诉 ERC：这个网络有外部电源驱动。", font=font(28), fill=MUTED)
    out = ART / "pwr.png"
    img.save(out)
    return out


def draw_label() -> Path:
    img, d = draw_base("三种标签：范围不同，别混用", "第 3 章 · 网络命名边界")
    cols = [
        ("局部标签", "当前图纸内", "页内短连接\n不跨子页", GREEN),
        ("层次标签", "子页 ↔ 父页", "子页输入/输出\n配合层次引脚", ORANGE),
        ("全局标签", "整个工程", "电源、复位、调试口\n跨所有图纸", RED),
    ]
    for i, (name, scope, desc, accent) in enumerate(cols):
        x = 120 + i * 590
        card(d, (x, 300, 540, 320), name, scope, desc, accent=accent)
    # local power symbol warning
    d.rounded_rectangle((120, 680, 1800, 920), radius=18, outline=RED, width=3)
    d.text((150, 710), "易错点", font=font(30, True), fill=RED)
    d.text((150, 770), "普通 +3V3 电源符号是全局连接：子页放一个，会和根图 +3V3 合并。", font=font(26), fill=INK)
    d.text((150, 825), "子页有独立稳压器？用局部电源符号，或改用不同网络名。", font=font(26), fill=INK)
    out = ART / "label.png"
    img.save(out)
    return out


def draw_hier() -> Path:
    img, d = draw_base("层次图：根图 + 子页，只暴露引脚", "第 3 章 · 把复杂度拆开")
    # root
    d.rounded_rectangle((280, 300, 740, 430), radius=16, outline=INK, width=3)
    d.text((430, 345), "根图纸 root", font=font(34, True), fill=INK)
    # sheets
    sheets = [("power", "5V / GND", 120), ("mcu", "SPI / I2C", 510), ("io", "LED / BTN", 900)]
    for name, nets, x in sheets:
        y = 560
        d.rounded_rectangle((x, y, x + 300, y + 140), radius=14, outline=ORANGE, width=3)
        d.text((x + 90, y + 24), name, font=font(32, True), fill=ORANGE)
        d.text((x + 60, y + 80), nets, font=font(24), fill=MUTED)
        # connector line
        cx = x + 150
        d.line((cx, 430, cx, 560), fill=INK, width=3)
        d.ellipse((cx - 6, 424, cx + 6, 436), fill=INK)
        d.ellipse((cx - 6, 554, cx + 6, 566), fill=INK)
    # right side steps
    d.rounded_rectangle((1260, 300, 1800, 760), radius=20, outline=(200, 185, 159), width=3)
    d.text((1300, 335), "建立子页流程", font=font(34, True), fill=ORANGE)
    steps = [
        "S：添加 Hierarchical Sheet",
        "命名子页，选择新建文件",
        "子页内画电路，放 H 标签",
        "根图 Sync Sheet Pins",
        "导线/标签接到引脚上",
    ]
    for i, s in enumerate(steps):
        y = 410 + i * 64
        d.text((1300, y), f"{i+1}.", font=font(28, True), fill=ORANGE)
        d.text((1350, y), s, font=font(26), fill=INK)
    d.text((120, 900), "层次标签不会自动出现在根图，必须手动 Sync Sheet Pins。", font=font(28), fill=RED)
    out = ART / "hier.png"
    img.save(out)
    return out


def draw_loop() -> Path:
    img, d = draw_base("ERC 处理循环：报告—定位—修正—复跑", "第 3 章 · 把检查变成习惯")
    # loop boxes
    nodes = [
        ("画原理图", 360, 360),
        ("跑 ERC", 640, 360),
        ("读报告", 640, 560),
        ("修正", 360, 560),
    ]
    for name, cx, cy in nodes:
        d.rounded_rectangle((cx - 110, cy - 45, cx + 110, cy + 45), radius=16, outline=INK, width=3, fill=(250, 242, 228))
        d.text((cx - 55, cy - 20), name, font=font(32, True), fill=INK)
    # arrows
    def arrow(x1, y1, x2, y2):
        d.line((x1, y1, x2, y2), fill=ORANGE, width=5)
        # simple head
        if x2 > x1 + 10:
            d.polygon([(x2, y2), (x2 - 14, y2 - 8), (x2 - 14, y2 + 8)], fill=ORANGE)
        elif x1 > x2 + 10:
            d.polygon([(x2, y2), (x2 + 14, y2 - 8), (x2 + 14, y2 + 8)], fill=ORANGE)
        elif y2 > y1 + 10:
            d.polygon([(x2, y2), (x2 - 8, y2 - 14), (x2 + 8, y2 - 14)], fill=ORANGE)
        else:
            d.polygon([(x2, y2), (x2 - 8, y2 + 14), (x2 + 8, y2 + 14)], fill=ORANGE)

    arrow(470, 360, 530, 360)
    arrow(640, 405, 640, 515)
    arrow(530, 560, 470, 560)
    arrow(360, 515, 360, 405)
    # exit
    d.line((750, 360, 900, 360), fill=GREEN, width=5)
    d.polygon([(900, 360), (886, 352), (886, 368)], fill=GREEN)
    d.rounded_rectangle((900, 315, 1120, 405), radius=16, outline=GREEN, width=3)
    d.text((930, 340), "0 errors", font=font(30, True), fill=GREEN)
    d.text((930, 372), "已解释排除项", font=font(22), fill=MUTED)
    # rules
    d.rounded_rectangle((120, 680, 1800, 920), radius=18, outline=(200, 185, 159), width=3)
    d.text((150, 710), "处理原则", font=font(30, True), fill=ORANGE)
    rules = [
        "先跑一遍不修改，导出基线；按类型分组处理，电源和未连接优先。",
        "一次只改一类，改完复跑；每条排除写理由，不要一键全部排除。",
    ]
    for i, r in enumerate(rules):
        d.text((150, 770 + i * 52), f"• {r}", font=font(26), fill=INK)
    out = ART / "loop.png"
    img.save(out)
    return out


def draw_intent() -> Path:
    img, d = draw_base("把设计意图写进原理图", "第 3 章 · 可检查，也可读懂")
    items = [
        ("No Connect", "有意不接", "未使用引脚放叉号\n不是漏画，也不是悬空", GREEN),
        ("PWR_FLAG", "外部电源存在", "只给 ERC 看的标志\n不替代导线/器件", ORANGE),
        ("跳线 / 0Ω", "器件内已连通", "原理图显示引脚\nPCB 同一网络无飞线", INK),
    ]
    for i, (name, role, desc, accent) in enumerate(items):
        x = 120 + i * 590
        card(d, (x, 300, 540, 360), name, role, desc, accent=accent)
    d.rounded_rectangle((120, 720, 1800, 920), radius=18, outline=(200, 185, 159), width=3)
    d.text((150, 750), "KiCad 10 扩展（选学）", font=font(30, True), fill=ORANGE)
    d.text((150, 810), "设计变体：同一工程输出 standard / lite / debug BOM。", font=font(26), fill=INK)
    d.text((150, 860), "局部电源符号：限制在当前图纸，解决子页独立电源域误合并。", font=font(26), fill=INK)
    out = ART / "intent.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 3 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "让原理图可检查", font=font(122, True), fill=INK)
    d.text((120, 630), "ERC、层次图与设计意图", font=font(56), fill=MUTED)
    d.text((120, 760), "错误定位 · PWR_FLAG · 标签范围 · 处理循环", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 3 章 · 让原理图可检查", font=font(30), fill=ORANGE)
    d.text((108, 300), "错误要尽早暴露", font=font(96, True), fill=INK)
    d.text((120, 470), "ERC 抓规则问题 · 标签定连接范围 · 排除必须写理由", font=font(36), fill=MUTED)
    d.text((120, 650), "下一章：符号分配与封装选型", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "引脚号、焊盘号、BOM 字段，在设计时同时核对。", font=font(30), fill=MUTED)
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
        r"ERC|PWR_FLAG|No Connect|Sync Sheet Pins|层次标签|全局标签|局部标签|层次图|根图|子页|BOM",
        "&H0953B4", text,
    )
    text = paint(r"不能代替导线|不要一键全排除|误合并|未连接|错误|冲突|没驱动", "&H2020C8", text)
    text = paint(r"复跑|定位|修正|写理由|可检查|尽早暴露|同时核对", "&H2E7D32", text)
    text = re.sub(r"(\+5V|\+3V3|GND|5\.1k|100nF|RESET|VCC)",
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
        ("erc", ["c01", "c02"]),
        ("pwr", ["c03", "c04"]),
        ("label", ["c05", "c06"]),
        ("hier", ["c07", "c08"]),
        ("loop", ["c09", "c10"]),
        ("intent", ["c11", "c12"]),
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
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    ART.mkdir(parents=True, exist_ok=True)
    draw_title()
    draw_erc()
    draw_pwr()
    draw_label()
    draw_hier()
    draw_loop()
    draw_intent()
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
