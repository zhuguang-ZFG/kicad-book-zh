#!/usr/bin/env python3
"""Build the chapter 4 overview episode: 从符号到封装.

Visual language matches chapter 1/2/3: warm paper, orange accents, burned-in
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
WORK = ROOT / ".tmp" / "ch04"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch04-whiteboard-final.mp4"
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
    ("c01", "lib", "符号定义电气连接，封装定义焊盘和占位，两者通过引脚编号连起来。"),
    ("c02", "lib", "符号库和封装库靠库表注册，项目库放工程里，用 KIPRJMOD 相对路径。"),
    ("c03", "name", "封装名包含库名、类型、尺寸和间距，先看引脚数、本体和能不能焊。"),
    ("c04", "pin", "引脚编号是唯一契约：符号 pin number 必须和封装 pad number 一一对应。"),
    ("c05", "pin", "二极管、三极管、连接器方向错位，ERC 往往抓不到，上电才暴露。"),
    ("c06", "assign", "分配封装三种入口：符号属性、Assign Footprints 批量分配、库浏览器。"),
    ("c07", "field", "BOM 是符号字段的导出结果，MPN、位号、封装、是否不装配要在设计时维护。"),
    ("c08", "field", "同一张 BOM 给采购、贴片厂和维修看，每一列都要有明确读者。"),
    ("c09", "f8", "封装分好后按 F8，同步原理图到 PCB，先审查新增、替换和删除清单。"),
    ("c10", "f8", "DNP 不是排除上板，Exclude from board 才不进 PCB；改封装要勾选替换选项。"),
    ("c11", "check", "导出前逐项核对方向、编号、尺寸、边界，换目录后库表仍要能打开。"),
    ("c12", "check", "下一章进入 PCB 编辑器：画板框、定叠层、设网类，再开始布局。"),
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


def draw_lib() -> Path:
    img, d = draw_base("库与库表：符号、封装从哪里来", "第 4 章 · 从符号到封装")
    cols = [
        ("符号库", ".kicad_sym", "原理图里的图形与引脚\n定义电气连接", ORANGE),
        ("封装库", ".pretty / .kicad_mod", "PCB 上的焊盘与占位\n定义物理安装", GREEN),
        ("库表", "sym-lib / fp-lib", "登记可用库与路径\n${KIPRJMOD} 相对路径", INK),
    ]
    for i, (name, role, desc, accent) in enumerate(cols):
        x = 120 + i * 590
        card(d, (x, 300, 540, 320), name, role, desc, accent=accent)
    d.rounded_rectangle((120, 690, 1800, 930), radius=18, outline=(200, 185, 159), width=3)
    d.text((150, 720), "关键规则", font=font(30, True), fill=ORANGE)
    rules = [
        "工程库表优先于全局库表；项目专用库放工程目录并入版本控制。",
        "已放置符号/封装能显示，不等于新电脑还能从库里更新或新选器件。",
    ]
    for i, r in enumerate(rules):
        d.text((150, 780 + i * 52), f"• {r}", font=font(26), fill=INK)
    out = ART / "lib.png"
    img.save(out)
    return out


def draw_name() -> Path:
    img, d = draw_base("封装命名：名字里就有防错信息", "第 4 章 · 先读懂，再分配")
    d.rounded_rectangle((120, 300, 1800, 430), radius=18, fill=(232, 220, 196))
    d.text((160, 335), "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", font=font(44, True), fill=INK)
    parts = [
        ("Package_SO", "封装库", 160),
        ("SOIC-8", "类型/引脚数", 460),
        ("3.9x4.9mm", "本体尺寸", 760),
        ("P1.27mm", "引脚间距", 1120),
    ]
    for name, desc, x in parts:
        d.line((x + 60, 430, x + 60, 500), fill=ORANGE, width=4)
        d.text((x, 520), name, font=font(30, True), fill=ORANGE)
        d.text((x, 565), desc, font=font(24), fill=MUTED)
    checks = [
        ("引脚数", "符号引脚和焊盘数量一致", GREEN),
        ("本体尺寸", "外壳/布局能放下", GREEN),
        ("引脚间距", "手焊/回流工艺可做", GREEN),
        ("默认封装", "可能不适合你的装配方式", RED),
    ]
    for i, (name, desc, accent) in enumerate(checks):
        x = 120 + (i % 2) * 860
        y = 670 + (i // 2) * 120
        d.rounded_rectangle((x, y, x + 800, y + 90), radius=14, outline=(200, 185, 159), width=2)
        d.text((x + 24, y + 24), name, font=font(30, True), fill=accent)
        d.text((x + 210, y + 26), desc, font=font(25), fill=INK)
    out = ART / "name.png"
    img.save(out)
    return out


def draw_pin() -> Path:
    img, d = draw_base("引脚编号是唯一契约", "第 4 章 · 名字可不同，编号必须一致")
    # symbol
    d.rounded_rectangle((180, 340, 620, 760), radius=16, outline=INK, width=4)
    d.text((330, 360), "Symbol", font=font(30, True), fill=ORANGE)
    pins = [("1", "VCC"), ("2", "GND"), ("3", "SCL"), ("4", "SDA")]
    for i, (n, name) in enumerate(pins):
        y = 450 + i * 70
        d.line((120, y, 180, y), fill=INK, width=4)
        d.text((140, y - 20), n, font=font(24, True), fill=ORANGE)
        d.text((210, y - 20), name, font=font(26), fill=INK)
    # footprint
    d.rounded_rectangle((1080, 360, 1500, 740), radius=16, outline=INK, width=4)
    d.text((1220, 380), "Footprint", font=font(30, True), fill=GREEN)
    pads = [(1120, 450, "1"), (1120, 550, "2"), (1420, 550, "4"), (1420, 450, "3")]
    for x, y, n in pads:
        d.rounded_rectangle((x, y - 22, x + 60, y + 22), radius=6, outline=INK, width=3)
        d.text((x + 20, y - 16), n, font=font(22, True), fill=GREEN)
    # mapping arrows
    for sy, py in [(450, 450), (520, 550), (590, 450), (660, 550)]:
        color = ORANGE
        d.line((620, sy, 1080, py), fill=color, width=2)
    d.text((760, 520), "按编号连", font=font(34, True), fill=ORANGE)
    d.text((760, 570), "不是按名字", font=font(28), fill=MUTED)
    d.rounded_rectangle((120, 840, 1800, 940), radius=16, outline=RED, width=3)
    d.text((150, 872), "高风险：二极管/LED极性、三极管BCE、连接器 pin1 方向错位，ERC 往往发现不了。", font=font(28), fill=RED)
    out = ART / "pin.png"
    img.save(out)
    return out


def draw_assign() -> Path:
    img, d = draw_base("分配封装：三种入口，逐项核对", "第 4 章 · 默认值不等于正确值")
    items = [
        ("符号属性", "单个修改", "双击符号\n在 Footprint 字段选择\n适合少量改动", ORANGE),
        ("Assign Footprints", "批量分配", "Tools → Assign Footprints\n按库筛选、按名搜索\n整张图第一次分配", GREEN),
        ("库浏览器/默认", "添加时带入", "有默认封装会自动填入\n也可双击符号名加入\n仍要核对装配方式", INK),
    ]
    for i, (name, role, desc, accent) in enumerate(items):
        x = 120 + i * 590
        card(d, (x, 300, 540, 360), name, role, desc, accent=accent)
    d.rounded_rectangle((120, 720, 1800, 930), radius=18, outline=(200, 185, 159), width=3)
    d.text((150, 750), "核对卡", font=font(30, True), fill=ORANGE)
    checks = ["方向", "编号", "尺寸", "边界"]
    for i, c in enumerate(checks):
        x = 320 + i * 340
        d.rounded_rectangle((x, 810, x + 250, 885), radius=14, outline=GREEN, width=3)
        d.text((x + 85, 830), c, font=font(32, True), fill=GREEN)
    d.text((150, 895), "默认封装可能是窄体/宽体、不同 pin 数；名字相同也不代表能互换。", font=font(24), fill=MUTED)
    out = ART / "assign.png"
    img.save(out)
    return out


def draw_field() -> Path:
    img, d = draw_base("字段与 BOM：设计时维护，导出时投影", "第 4 章 · 让采购、贴片、维修都能读")
    rows = [
        ("Reference", "R1,R2,U1", "贴片定位", GREEN),
        ("Value", "10k / ATtiny85", "功能识别", GREEN),
        ("Footprint", "SOIC-8_3.9x4.9mm", "装配匹配", GREEN),
        ("MPN", "ATTINY85-20SU", "采购依据", ORANGE),
        ("DNP", "0 / 1", "变体装配", ORANGE),
    ]
    d.rounded_rectangle((120, 290, 1080, 360), radius=12, fill=(232, 220, 196))
    for i, h in enumerate(("字段", "示例", "读者价值")):
        d.text((150 + i * 320, 308), h, font=font(28, True), fill=INK)
    for r, (field, ex, who, accent) in enumerate(rows):
        y = 375 + r * 92
        fill = (250, 242, 228) if r % 2 == 0 else None
        if fill:
            d.rounded_rectangle((120, y - 8, 1080, y + 70), radius=10, fill=fill)
        d.text((150, y), field, font=font(28, True), fill=accent)
        d.text((470, y), ex, font=font(24), fill=INK)
        d.text((790, y), who, font=font(24), fill=MUTED)
    d.rounded_rectangle((1140, 300, 1800, 860), radius=20, outline=(200, 185, 159), width=3)
    d.text((1180, 335), "三类读者", font=font(34, True), fill=ORANGE)
    readers = [
        ("采购", "看 MPN、数量、替代料", ORANGE),
        ("贴片厂", "看 Reference、Footprint、位号", GREEN),
        ("维修/测试", "看 Description、Notes、变体", INK),
    ]
    for i, (name, desc, accent) in enumerate(readers):
        y = 430 + i * 130
        d.text((1180, y), name, font=font(32, True), fill=accent)
        d.text((1180, y + 46), desc, font=font(24), fill=MUTED)
    d.text((120, 940), "没有读者的列删掉；有读者的列不能为空。BOM 不能等导出才补。", font=font(26), fill=RED)
    out = ART / "field.png"
    img.save(out)
    return out


def draw_f8() -> Path:
    img, d = draw_base("F8：把原理图正向同步到 PCB", "第 4 章 · 审清单，再应用")
    steps = [
        ("1", "保存原理图", "唯一参考号\nFootprint 已分配"),
        ("2", "F8 更新", "Tools → Update PCB\nfrom Schematic"),
        ("3", "审查清单", "新增 / 替换 / 删除\n先看再点 Update"),
        ("4", "放置并保存", "画布单击放下\n核对位号和飞线"),
    ]
    for i, (n, title, desc) in enumerate(steps):
        x = 120 + i * 430
        d.rounded_rectangle((x, 330, x + 380, 560), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 24, 350), n, font=font(34, True), fill=ORANGE)
        d.text((x + 70, 350), title, font=font(30, True), fill=INK)
        for j, line in enumerate(desc.split("\n")):
            d.text((x + 24, 420 + j * 40), line, font=font(24), fill=MUTED)
        if i < len(steps) - 1:
            d.line((x + 380, 445, x + 430, 445), fill=ORANGE, width=5)
            d.polygon([(x + 430, 445), (x + 416, 437), (x + 416, 453)], fill=ORANGE)
    d.rounded_rectangle((120, 640, 1800, 930), radius=18, outline=RED, width=3)
    d.text((150, 670), "边界要分清", font=font(30, True), fill=RED)
    warnings = [
        "DNP = 不装配，不等于 Exclude from board；后者才不会同步到 PCB。",
        "改了 Footprint 要检查 Replace footprints；Delete footprints with no symbols 需谨慎。",
        "Re-link by reference designators 通常保持关闭，只在 UUID 链接丢失时使用。",
    ]
    for i, w in enumerate(warnings):
        d.text((150, 730 + i * 56), f"• {w}", font=font(25), fill=INK)
    out = ART / "f8.png"
    img.save(out)
    return out


def draw_check() -> Path:
    img, d = draw_base("上板前最后核对：方向、编号、尺寸、边界", "第 4 章 · 封装分配完成后的验收")
    checks = [
        ("方向", "Pin 1 / 极性 / 连接器朝向", "丝印与实物一致", GREEN),
        ("编号", "pin number = pad number", "逐脚对照数据手册", GREEN),
        ("尺寸", "本体/间距/焊盘", "能放下、能焊接", ORANGE),
        ("边界", "courtyard 不侵入", "相邻器件可装配", ORANGE),
    ]
    for i, (name, rule, desc, accent) in enumerate(checks):
        x = 120 + (i % 2) * 860
        y = 300 + (i // 2) * 210
        d.rounded_rectangle((x, y, x + 800, y + 170), radius=18, outline=(200, 185, 159), width=3)
        d.text((x + 28, y + 24), name, font=font(38, True), fill=accent)
        d.text((x + 28, y + 78), rule, font=font(28), fill=INK)
        d.text((x + 28, y + 122), desc, font=font(24), fill=MUTED)
    d.rounded_rectangle((120, 760, 1800, 940), radius=18, fill=(232, 220, 196))
    d.text((150, 795), "验收清单", font=font(30, True), fill=ORANGE)
    d.text((150, 850), "每个符号都有封装；BOM 字段完整；库表相对路径可移植；F8 同步后位号与飞线一致。", font=font(27), fill=INK)
    d.text((150, 895), "下一章：进入 PCB 编辑器，画板框、定叠层、设网类。", font=font(27), fill=MUTED)
    out = ART / "check.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 4 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "从符号到封装", font=font(122, True), fill=INK)
    d.text((120, 630), "库表、封装分配与 BOM", font=font(56), fill=MUTED)
    d.text((120, 760), "编号契约 · 字段维护 · F8 同步", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 4 章 · 从符号到封装", font=font(30), fill=ORANGE)
    d.text((108, 300), "封装不是选名字", font=font(96, True), fill=INK)
    d.text((120, 470), "编号一致 · 字段完整 · F8 前审清单", font=font(36), fill=MUTED)
    d.text((120, 650), "下一章：进入 PCB 编辑器", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "画板框、定叠层、设网类，把连接关系变成可制造板子。", font=font(30), fill=MUTED)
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
        r"封装|符号|库表|BOM|F8|MPN|DNP|Exclude from board|Assign Footprints|KIPRJMOD|pin number|pad number",
        "&H0953B4", text,
    )
    text = paint(r"不能代替|不等于|错位|往往抓不到|谨慎|不能为空", "&H2020C8", text)
    text = paint(r"逐项核对|在设计时维护|先审查|同时核对|可移植|一致", "&H2E7D32", text)
    text = re.sub(r"(SOIC-8|3\.9x4\.9mm|P1\.27mm|Pin 1|UUID)",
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
        ("lib", ["c01", "c02"]),
        ("name", ["c03"]),
        ("pin", ["c04", "c05"]),
        ("assign", ["c06"]),
        ("field", ["c07", "c08"]),
        ("f8", ["c09", "c10"]),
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
    draw_lib()
    draw_name()
    draw_pin()
    draw_assign()
    draw_field()
    draw_f8()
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
