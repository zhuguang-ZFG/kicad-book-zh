#!/usr/bin/env python3
"""Build the chapter 5 overview episode: 板框与叠层.

Visual language matches chapter 4: warm paper, orange accents, burned-in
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
WORK = ROOT / ".tmp" / "ch05"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch05-whiteboard-final.mp4"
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
    ("c01", "outline", "板框先于布局，画在 Edge.Cuts 层，必须闭合、首尾精确重合，不能有缺口或交叉。"),
    ("c02", "outline", "内轮廓是镂空；Margin 只做图形提示，真正禁布区域要用 Rule Area 规则区。"),
    ("c03", "stackup", "两层板适合低速低密度；四层板的价值是完整参考平面和阻抗控制，不是盲目加层。"),
    ("c04", "stackup", "叠层参数要写给工厂：铜厚、芯板、半固化片、阻焊和成品厚度，1.6 毫米不是实心材料。"),
    ("c05", "netclass", "USB-C 仅供电项目只建 Default 和 Power 两个网类；D 正 D 负不布线，不建差分网类。"),
    ("c06", "netclass", "线宽按电流、铜厚和温升计算并留余量；间距看工艺和电压，DRC 只检查你写进规则的值。"),
    ("c07", "drc", "例外约束写进 .kicad_dru，用自定义规则或规则编辑器维护，文件头 version 1 不能省。"),
    ("c08", "drc", "改完先点 Check rule syntax；文件里越靠后的规则越先检查，更具体的规则要写在后面。"),
    ("c09", "hierarchy", "Board Setup 最小值是硬下限，网类给默认值，自定义规则处理例外，但都不能突破地板。"),
    ("c10", "hierarchy", "间距冲突取较大值；网类线宽是默认不是强制，真正要强制必须写自定义规则。"),
    ("c11", "check", "验收前看 3D 闭合、安装孔对齐、Default 和 Power 成员正确，D 正 D 负不参与布线。"),
    ("c12", "check", "下一章按机械、电源、核心、外设、测试点顺序布局，每摆一组都检查回流路径。"),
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


def draw_outline() -> Path:
    img, d = draw_base("板框与边界：Edge.Cuts 先于布局", "第 5 章 · 机械边界决定一切")
    # board outline
    bx, by, bw, bh = 170, 320, 760, 520
    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=36, outline=ORANGE, width=8)
    d.text((bx + 240, by - 44), "Edge.Cuts 闭合轮廓", font=font(30, True), fill=ORANGE)
    # mounting holes
    for hx, hy in [(bx + 52, by + 52), (bx + bw - 52, by + 52), (bx + 52, by + bh - 52), (bx + bw - 52, by + bh - 52)]:
        d.ellipse((hx - 24, hy - 24, hx + 24, hy + 24), outline=INK, width=4)
        d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), outline=INK, width=2)
    d.text((bx + 30, by + 96), "M2.5 安装孔 ×4", font=font(24), fill=MUTED)
    # inner cutout
    cx, cy = bx + 430, by + 300
    d.rounded_rectangle((cx, cy, cx + 200, cy + 120), radius=12, outline=RED, width=4)
    d.text((cx + 28, cy + 40), "内轮廓镂空", font=font(24, True), fill=RED)
    # dimension
    d.line((bx, by + bh + 50, bx + bw, by + bh + 50), fill=MUTED, width=3)
    d.line((bx, by + bh + 35, bx, by + bh + 65), fill=MUTED, width=3)
    d.line((bx + bw, by + bh + 35, bx + bw, by + bh + 65), fill=MUTED, width=3)
    d.text((bx + 310, by + bh + 58), "40 mm", font=font(26, True), fill=MUTED)
    d.line((bx + bw + 50, by, bx + bw + 50, by + bh), fill=MUTED, width=3)
    d.line((bx + bw + 35, by, bx + bw + 65, by), fill=MUTED, width=3)
    d.line((bx + bw + 35, by + bh, bx + bw + 65, by + bh), fill=MUTED, width=3)
    d.text((bx + bw + 58, by + bh // 2 - 16), "30\nmm", font=font(24, True), fill=MUTED)

    # right side cards
    items = [
        ("Edge.Cuts", "物理板边", "闭合、首尾重合\n不能缺口/重叠/交叉", ORANGE),
        ("Margin", "图形提示", "不参与 DRC\n不能当禁布边界", MUTED),
        ("Rule Area", "规则区", "真正禁布/限高/限过孔\nCtrl+Shift+K", GREEN),
    ]
    for i, (name, role, desc, accent) in enumerate(items):
        card(d, (1060, 300 + i * 230, 740, 190), name, role, desc, accent=accent)
    d.text((120, 950), "缺口、重叠、交叉都会让轮廓畸形；Board Area Shadow 和 DRC 要确认闭合。", font=font(25), fill=RED)
    out = ART / "outline.png"
    img.save(out)
    return out


def draw_stackup() -> Path:
    img, d = draw_base("叠层选择：两层还是四层", "第 5 章 · 参考平面与阻抗控制")
    # 2-layer
    d.rounded_rectangle((120, 300, 860, 650), radius=20, outline=(200, 185, 159), width=3)
    d.text((150, 325), "两层板  1.6 mm", font=font(34, True), fill=ORANGE)
    layers2 = [("F.Cu 信号/元件", ORANGE), ("Core 1.51 mm", MUTED), ("B.Cu 信号/地", GREEN)]
    for i, (name, color) in enumerate(layers2):
        y = 410 + i * 70
        h = 54 if i != 1 else 54
        d.rounded_rectangle((160, y, 820, y + h), radius=8, outline=color, width=3)
        d.text((190, y + 10), name, font=font(26, True), fill=color)
    d.text((150, 680), "适合低速、低密度；回流路径要自己规划", font=font(24), fill=MUTED)

    # 4-layer
    d.rounded_rectangle((940, 300, 1800, 760), radius=20, outline=(200, 185, 159), width=3)
    d.text((970, 325), "四层板  1.6 mm", font=font(34, True), fill=GREEN)
    layers4 = [
        ("F.Cu 信号", ORANGE), ("Prepreg", MUTED), ("In1.Cu GND", GREEN),
        ("Core", MUTED), ("In2.Cu Power", ORANGE), ("Prepreg", MUTED), ("B.Cu 信号", ORANGE),
    ]
    for i, (name, color) in enumerate(layers4):
        y = 395 + i * 48
        d.rounded_rectangle((980, y, 1760, y + 40), radius=6, outline=color, width=2)
        d.text((1010, y + 6), name, font=font(22, True), fill=color)
    d.text((970, 780), "完整参考平面、阻抗控制更稳；成本和加工周期更高", font=font(24), fill=MUTED)

    d.rounded_rectangle((120, 820, 1800, 940), radius=16, fill=(232, 220, 196))
    d.text((150, 848), "交付工厂的不是“1.6mm”三个字", font=font(30, True), fill=ORANGE)
    d.text((150, 895), "要写清：层序、铜厚、芯板/半固化片厚度、介电常数、阻焊、阻抗要求、成品厚度。", font=font(25), fill=INK)
    out = ART / "stackup.png"
    img.save(out)
    return out


def draw_netclass() -> Path:
    img, d = draw_base("网类：让不同网络各用各的约束", "第 5 章 · Default / Power / 可选 USB")
    rows = [
        ("Default", "普通 GPIO、LED", "0.20 / 0.20 mm", "0.6/0.3 mm", GREEN),
        ("Power", "VBUS、+5V、+3V3、GND", "0.50 / 0.25 mm", "0.8/0.4 mm", ORANGE),
        ("USB(可选)", "D+、D- 数据版才建", "按阻抗/叠层计算", "按计算结果", MUTED),
    ]
    d.rounded_rectangle((120, 300, 1800, 370), radius=12, fill=(232, 220, 196))
    for i, h in enumerate(("网类", "成员", "线宽/间距", "过孔")):
        x = [150, 430, 1020, 1460][i]
        d.text((x, 318), h, font=font(28, True), fill=INK)
    for r, (name, members, size, via, accent) in enumerate(rows):
        y = 390 + r * 100
        fill = (250, 242, 228) if r % 2 == 0 else None
        if fill:
            d.rounded_rectangle((120, y - 10, 1800, y + 72), radius=10, fill=fill)
        d.text((150, y), name, font=font(30, True), fill=accent)
        d.text((430, y + 2), members, font=font(25), fill=INK)
        d.text((1020, y + 2), size, font=font(25), fill=INK)
        d.text((1460, y + 2), via, font=font(25), fill=INK)

    notes = [
        ("本项目", "USB-C 仅供电：D+/D- 不布线，基线只建 Default 和 Power。", GREEN),
        ("线宽", "按电流、铜厚、温升计算，留 50% 余量；用 PCB Calculator 或工厂计算器复核。", ORANGE),
        ("间距", "看工艺最小值，也看电压。220V 不能靠 0.2mm 默认规则。", RED),
    ]
    for i, (name, desc, accent) in enumerate(notes):
        x = 120 + i * 590
        d.rounded_rectangle((x, 720, x + 540, 930), radius=16, outline=(200, 185, 159), width=3)
        d.text((x + 24, y + 0) if False else (x + 24, 745), name, font=font(30, True), fill=accent)
        # wrap desc manually
        if i == 0:
            lines = ["USB-C 仅供电：D+/D- 不布线，", "基线只建 Default 和 Power。"]
        elif i == 1:
            lines = ["按电流、铜厚、温升计算，", "留 50% 余量并复核。"]
        else:
            lines = ["看工艺最小值，也看电压。", "220V 不能靠 0.2mm 默认规则。"]
        for j, line in enumerate(lines):
            d.text((x + 24, 800 + j * 38), line, font=font(24), fill=INK)
    out = ART / "netclass.png"
    img.save(out)
    return out


def draw_drc() -> Path:
    img, d = draw_base("自定义 DRC 规则：把例外写成代码", "第 5 章 · .kicad_dru 与规则编辑器")
    # code box
    d.rounded_rectangle((120, 300, 980, 760), radius=18, fill=(36, 40, 36))
    d.text((150, 325), ".kicad_dru", font=font(28, True), fill=(140, 220, 140))
    code = [
        "(version 1)",
        "",
        '(rule "USB connector edge clearance"',
        "  (constraint edge_clearance (min 1.0mm))",
        '  (condition "A.memberOfFootprint(\'J1\')"))',
    ]
    for i, line in enumerate(code):
        color = (220, 220, 170) if "rule" in line else (180, 220, 255) if "constraint" in line or "condition" in line else (210, 210, 210)
        if i == 0:
            color = (255, 180, 120)
        d.text((160, 390 + i * 56), line, font=font(24), fill=color)
    d.text((150, 700), "用 Custom Rules / Design Rule Editor 维护", font=font(22), fill=(160, 160, 160))

    # right notes
    items = [
        ("version 1", "文件头不能省", "缺少会导致规则无法正确读取", RED),
        ("Check rule syntax", "改完先检查语法", "语法错误时 DRC 根本不运行", ORANGE),
        ("后写先检查", "更具体规则写后面", "文件越靠后越先被检查", GREEN),
    ]
    for i, (name, role, desc, accent) in enumerate(items):
        card(d, (1040, 300 + i * 210, 760, 175), name, role, desc, accent=accent)
    d.text((120, 950), "规则名要写清用途；半年后回看，名字本身就能说明为什么存在。", font=font(25), fill=MUTED)
    out = ART / "drc.png"
    img.save(out)
    return out


def draw_hierarchy() -> Path:
    img, d = draw_base("规则三层：硬下限、网类、例外", "第 5 章 · DRC 规则优先级")
    # floor
    d.rounded_rectangle((120, 760, 1800, 860), radius=16, fill=(210, 190, 160), outline=(160, 140, 110), width=4)
    d.text((150, 792), "Board Setup → Constraints：最小值硬下限", font=font(34, True), fill=INK)
    d.text((1080, 794), "任何网类/自定义规则都不能突破", font=font(26, True), fill=RED)

    # layers above floor
    blocks = [
        (250, 560, 620, 160, "网类规则", "Default / Power\n线宽/过孔默认值\n间距冲突取较大", GREEN),
        (980, 560, 620, 160, "自定义规则 .kicad_dru", "处理例外与特殊区域\n更具体写在后面\n命中后不再继续", ORANGE),
        (430, 360, 980, 150, "DRC 实际执行", "先确认哪一层生效，再改数值\n语法错误 = DRC 不运行", INK),
    ]
    for x, y, w, h, name, desc, accent in blocks:
        d.rounded_rectangle((x, y, x + w, y + h), radius=18, outline=accent, width=4)
        d.text((x + 24, y + 20), name, font=font(32, True), fill=accent)
        for i, line in enumerate(desc.split("\n")):
            d.text((x + 24, y + 68 + i * 34), line, font=font(23), fill=INK)

    # arrows to floor
    for x in [560, 1290]:
        d.line((x, 720, x, 760), fill=MUTED, width=4)
        d.polygon([(x, 760), (x - 10, 746), (x + 10, 746)], fill=MUTED)
    d.text((120, 900), "网类线宽/过孔是默认值，不是强制；要强制必须写自定义规则。", font=font(25), fill=MUTED)
    out = ART / "hierarchy.png"
    img.save(out)
    return out


def draw_check() -> Path:
    img, d = draw_base("验收清单：板框、叠层、规则都要对", "第 5 章 · 进入布局前的最后确认")
    checks = [
        ("板框闭合", "Edge.Cuts 无缺口/交叉\n3D 视图确认实体", GREEN),
        ("安装孔对齐", "与外壳螺丝柱位置一致\n螺丝头和垫圈有空间", GREEN),
        ("网类正确", "只建 Default / Power\nD+/D- 不参与布线", ORANGE),
        ("规则生效", "version 1 + 语法检查\nDRC 能触发自定义规则", ORANGE),
    ]
    for i, (name, rule, accent) in enumerate(checks):
        x = 120 + (i % 2) * 860
        y = 300 + (i // 2) * 210
        d.rounded_rectangle((x, y, x + 800, y + 170), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 28, y + 24), name, font=font(38, True), fill=accent)
        for j, line in enumerate(rule.split("\n")):
            d.text((x + 28, y + 78 + j * 38), line, font=font(26), fill=INK)
    d.rounded_rectangle((120, 760, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 792), "下一章：布局", font=font(30, True), fill=ORANGE)
    d.text((150, 845), "按机械、电源、核心、外设、测试点顺序摆放；每摆一组检查与板框、外壳和回流路径的关系。", font=font(27), fill=INK)
    d.text((150, 895), "先把器件放对位置，再考虑走线好不好看。", font=font(27), fill=MUTED)
    out = ART / "check.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 5 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "板框与叠层", font=font(122, True), fill=INK)
    d.text((120, 630), "机械边界、层栈和设计规则", font=font(56), fill=MUTED)
    d.text((120, 760), "Edge.Cuts · 网类 · .kicad_dru", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 5 章 · 板框与叠层", font=font(30), fill=ORANGE)
    d.text((108, 300), "先定边界，再谈布局", font=font(96, True), fill=INK)
    d.text((120, 470), "闭合板框 · 明确叠层 · 规则落地", font=font(36), fill=MUTED)
    d.text((120, 650), "下一章：布局", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "按机械、电源、核心、外设、测试点摆放器件，检查回流路径。", font=font(30), fill=MUTED)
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
        r"Edge\.Cuts|Margin|Rule Area|网类|Default|Power|DRC|\.kicad_dru|Board Setup|Constraints|Physical Stackup",
        "&H0953B4", text,
    )
    text = paint(r"不能代替|不能突破|不运行|不能省|不要先摆满|危险|错", "&H2020C8", text)
    text = paint(r"闭合|先检查语法|更具体.*后面|完整参考面|真正禁布", "&H2E7D32", text)
    text = re.sub(r"(40 mm|30 mm|1\.6 mm|0\.2mm|0\.20 mm|0\.25 mm|0\.50 mm|1\.0 mm|M2\.5|Ctrl\+Shift\+K|USB-C|D 正 D 负|version 1)",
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
        ("outline", ["c01", "c02"]),
        ("stackup", ["c03", "c04"]),
        ("netclass", ["c05", "c06"]),
        ("drc", ["c07", "c08"]),
        ("hierarchy", ["c09", "c10"]),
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
    draw_outline()
    draw_stackup()
    draw_netclass()
    draw_drc()
    draw_hierarchy()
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
