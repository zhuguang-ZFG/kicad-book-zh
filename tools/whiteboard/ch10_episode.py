#!/usr/bin/env python3
"""Build the chapter 10 narrated whiteboard episode and Bilibili covers."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
import wave
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tmp" / "ch10"
DIST = ROOT / "yuyu-book" / "dist"
OUT = DIST / "ch10-bilibili-master.mp4"
VOICE, RATE = "zh-CN-YunyangNeural", "+3%"
SR, FPS = 48_000, 30
LEAD, GAP, TAIL = 120_000, 13_440, 144_000  # Narration samples.
PAPER = (245, 235, 215)
CARD = (252, 244, 228)
INK = (29, 40, 38)
LINE = (200, 185, 159)
MUTED = (104, 98, 82)
ORANGE = (180, 83, 9)
BLUE = (9, 83, 180)
GREEN = (50, 112, 60)
RED = (173, 42, 35)


@cache
def font(size: int, kind: str = "regular") -> ImageFont.FreeTypeFont:
    name = {"regular": "msyh.ttc", "bold": "msyhbd.ttc", "mono": "consola.ttf"}[kind]
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)


def base(title: str, kicker: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1919, 5), fill=ORANGE)
    d.text((120, 92), kicker, font=font(28, "bold"), fill=ORANGE)
    d.text((112, 139), title, font=font(64, "bold"), fill=INK)
    return img, d


def box(d: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], fill=CARD) -> None:
    d.rounded_rectangle(xy, radius=18, fill=fill, outline=LINE, width=3)


def note(d: ImageDraw.ImageDraw, heading: str, text: str) -> None:
    box(d, (120, 810, 1800, 940), (233, 220, 196))
    d.text((148, 826), heading, font=font(29, "bold"), fill=ORANGE)
    d.text((148, 874), text, font=font(27), fill=INK)


def tag(d: ImageDraw.ImageDraw, x: int, y: int, text: str, color: tuple[int, int, int]) -> None:
    width = int(font(23, "bold").getlength(text)) + 34
    d.rounded_rectangle((x, y, x + width, y + 44), radius=12, outline=color, width=3)
    d.text((x + 17, y + 6), text, font=font(23, "bold"), fill=color)


def code(d: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], heading: str,
         lines: tuple[str, ...], size: int = 24) -> None:
    x0, y0, x1, y1 = xy
    box(d, (x0, y0, x1, y1), INK)
    d.text((x0 + 30, y0 + 27), heading, font=font(27, "bold"), fill=(243, 185, 115))
    gap = min(size + 24, max(size + 6, (y1 - y0 - 130) // max(1, len(lines) - 1)))
    for i, line in enumerate(lines):
        d.text((x0 + 30, y0 + 96 + i * gap), line, font=font(size, "mono"), fill=CARD)


def package() -> Image.Image:
    img, d = base("制造包：四类文件，各有读者", "第 10 章 · 输出制造文件")
    cards = (
        ("裸板制造", "Gerber + Excellon", "板厂：光绘、蚀刻、钻孔", "层名可读，逐层核对", "必需", GREEN),
        ("贴装", "POS + BOM", "组装厂：编程、备料", "委托组装时必需", "按需", ORANGE),
        ("结构", "STEP", "结构：外壳与干涉检查", "板厚与外形要一致", "可选", BLUE),
        ("交接", "README + Jobset", "工厂：版本、层数、工艺", "原点与单位写清楚", "必需", GREEN),
    )
    for i, (name, files, role, detail, label, color) in enumerate(cards):
        x, y = 120 + (i % 2) * 860, 280 + (i // 2) * 260
        box(d, (x, y, x + 820, y + 226))
        d.text((x + 30, y + 24), name, font=font(38, "bold"), fill=INK)
        d.text((x + 30, y + 82), files, font=font(28, "bold"), fill=ORANGE)
        d.text((x + 30, y + 134), role, font=font(25), fill=INK)
        d.text((x + 30, y + 178), detail, font=font(24), fill=MUTED)
        tag(d, x + 660, y + 24, label, color)
    note(d, "可选文件只在工厂明确要求时加入", "多给不会更专业，只会增加误读；README 与 Gerber、钻孔同时交付。")
    return img


def gerber() -> Image.Image:
    img, d = base("Gerber：逐层导出，先固定原点", "第 10 章 · 每一层都要有名字和用途")
    code(d, (120, 280, 1180, 770), "kicad-cli · Gerber 导出", (
        "kicad-cli pcb export gerbers \\",
        "  usb_breath_led.kicad_pcb \\",
        "  --output fab/gerbers/ \\",
        '  --layers "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" \\',
        "  --subtract-soldermask --check-zones \\",
        "  --use-drill-file-origin",
    ), 21)
    box(d, (1210, 280, 1800, 770))
    d.text((1240, 306), "导出前", font=font(30, "bold"), fill=ORANGE)
    for i, line in enumerate(("原点已放置并保存", "层名与叠层一致", "阻焊、丝印按需")):
        d.text((1240, 360 + i * 52), "· " + line, font=font(25), fill=INK)
    d.line((1240, 525, 1770, 525), fill=LINE, width=2)
    d.text((1240, 548), "导出后", font=font(30, "bold"), fill=BLUE)
    for i, line in enumerate(("镜像方向正确", "阻焊开窗覆盖焊盘", "板框闭合", "丝印不压焊盘")):
        d.text((1240, 600 + i * 40), "· " + line, font=font(24), fill=INK)
    note(d, "--subtract-soldermask 只删压焊盘的丝印", "它不改铜层，也不改阻焊开窗；开窗大小是封装与阻焊设计的问题。")
    return img


def drill() -> Image.Image:
    img, d = base("钻孔：plot 和 absolute 不是一回事", "第 10 章 · 原点只认一个")
    box(d, (120, 280, 980, 770))
    d.rectangle((210, 390, 880, 700), fill=(250, 242, 228), outline=INK, width=4)
    d.ellipse((282, 610, 338, 666), outline=ORANGE, width=6)
    d.line((310, 575, 310, 700), fill=ORANGE, width=3)
    d.line((245, 638, 375, 638), fill=ORANGE, width=3)
    d.text((244, 706), "drill/place 原点", font=font(24, "bold"), fill=ORANGE)
    d.ellipse((222, 402, 238, 418), fill=RED)
    d.text((252, 398), "absolute：页面左上角", font=font(23), fill=RED)
    d.line((250, 430, 290, 600), fill=RED, width=2)
    d.ellipse((770, 530, 830, 590), outline=BLUE, width=5)
    d.line((800, 500, 800, 620), fill=BLUE, width=3)
    d.line((740, 560, 860, 560), fill=BLUE, width=3)
    d.text((742, 622), "抽查孔位", font=font(23), fill=BLUE)
    code(d, (1010, 280, 1800, 770), "kicad-cli · 钻孔", (
        "kicad-cli pcb export drill \\",
        "  usb_breath_led.kicad_pcb \\",
        "  --output fab/ \\",
        "  --format excellon \\",
        "  --drill-origin plot \\",
        "  --excellon-units mm \\",
        "  --generate-map \\",
        "  --map-format gerberx2",
    ), 23)
    note(d, "先放原点，再导出", "absolute 是页面左上角，plot 才是 drill/place 原点；混用就得到两套坐标。")
    return img


def pos() -> Image.Image:
    img, d = base("坐标与 BOM：贴装读同一套原点", "第 10 章 · 位号、锚点、角度、面别")
    box(d, (120, 280, 1120, 770))
    columns = (("Ref", 150), ("Val", 300), ("Package", 480), ("PosX", 760), ("PosY", 870),
               ("Rot", 990), ("Side", 1050))
    for name, x in columns:
        d.text((x, 306), name, font=font(24, "bold"), fill=ORANGE)
    rows = (
        ("R1", "10k", "R_0402", "12.40", "8.20", "0", "top"),
        ("U1", "ATtiny85", "SOIC-8", "20.10", "12.60", "90", "top"),
        ("J1", "USB-C", "USB_C_16P", "4.50", "6.30", "0", "top"),
    )
    for i, row in enumerate(rows):
        y = 370 + i * 62
        d.line((150, y - 10, 1090, y - 10), fill=LINE, width=2)
        for (name, x), value in zip(columns, row):
            d.text((x, y), value, font=font(23, "mono" if name in ("PosX", "PosY", "Rot") else "regular"),
                   fill=RED if name == "PosY" else INK)
    d.text((480, 580), "PosY = -footprint_pos.y", font=font(29, "bold"), fill=RED)
    d.text((480, 630), "底层 X 是否镜像，按组装厂模板确认", font=font(26), fill=INK)
    d.text((480, 690), "锚点是封装原点，不是自动计算的质心", font=font(26), fill=MUTED)
    code(d, (1150, 280, 1800, 580), "POS", (
        "kicad-cli pcb export pos \\",
        "  usb_breath_led.kicad_pcb \\",
        "  --output fab/usb_breath_led-pos.csv \\",
        "  --format csv --units mm \\",
        "  --use-drill-file-origin --side both",
    ), 20)
    code(d, (1150, 600, 1800, 800), "BOM", (
        "kicad-cli sch export bom \\",
        "  usb_breath_led.kicad_sch \\",
        "  --output fab/usb_breath_led-bom.csv \\",
        '  --fields "Reference,Value,Footprint,QUANTITY,MPN"',
    ), 19)
    note(d, "数量字段写 QUANTITY", "Qty 只是 --labels 的显示名；位号不要带空格，DNP 单独标注。")
    return img


def bottom() -> Image.Image:
    img, d = base("底层坐标对不上：先定位，再补偿", "第 10 章 · 别把网上的角度修正套到整批")
    headers = (("看到的", 150), ("先查", 560), ("下一步", 1120))
    for name, x in headers:
        d.text((x, 296), name, font=font(26, "bold"), fill=ORANGE)
    rows = (
        ("只有某个位号偏", "封装锚点 ≠ 贴装中心", "查该封装，不要平移整份 CPL"),
        ("两个参照同向偏", "POS 原点偏移", "核对 --use-drill-file-origin"),
        ("偏差随距离变大", "单位或比例", "用两个基准点间距复核 mm/in"),
        ("只有底层 X 镜像", "底面坐标约定", "仅在模板要求时试 --bottom-negate-x"),
        ("中心对齐、方向错", "角度视角或器件方向", "对照 pin 1，必要时让工厂确认"),
    )
    for i, (seen, check, action) in enumerate(rows):
        y = 350 + i * 88
        box(d, (120, y - 12, 1800, y + 62))
        d.text((150, y), seen, font=font(26, "bold"), fill=INK)
        d.text((560, y), check, font=font(25), fill=BLUE)
        d.text((1120, y), action, font=font(24), fill=INK)
    note(d, "issue #636 截至核对时仍未解决", "预览与工程师视图冲突时暂停下单；DFM 通过不等于方向验收。")
    return img


def jobset() -> Image.Image:
    img, d = base("Jobset：参数固化，CI 只认退出码", "第 10 章 · 一条命令重建制造文件")
    code(d, (120, 280, 1100, 770), "kicad-cli · jobset", (
        "kicad-cli jobset run \\",
        "  usb_breath_led.kicad_pro \\",
        "  --file usb_breath_led.kicad_jobset",
        "",
        "# single destination",
        "kicad-cli jobset run ... \\",
        '  --output "DESTINATION"',
    ), 24)
    box(d, (1130, 280, 1800, 770))
    for i, (head, body) in enumerate((
        ("--output 选描述或 ID", "不是输出目录；不写就跑全部"),
        ("任一 destination 失败", "返回非零；CI 必须检查退出码"),
        ("DRC 违规仍可能发布", "命令结束不代表可以打包"),
    )):
        y = 306 + i * 150
        d.text((1160, y), head, font=font(30, "bold"), fill=ORANGE if i == 0 else BLUE)
        d.text((1160, y + 54), body, font=font(26), fill=INK)
        if i < 2:
            d.line((1160, y + 112, 1770, y + 112), fill=LINE, width=2)
    note(d, "描述必须唯一", "重复描述会一个都不运行；要严格 fail-fast，就按 destination 分别运行。")
    return img


def packing() -> Image.Image:
    img, d = base("打包前：从空目录重新导出", "第 10 章 · 一套文件，一次交付")
    code(d, (120, 280, 1000, 770), "fab/", (
        "├── gerbers/",
        "│   ├── usb_breath_led-F_Cu.gbr",
        "│   ├── usb_breath_led-B_Cu.gbr",
        "│   └── ...",
        "├── usb_breath_led*.drl",
        "├── usb_breath_led-pos.csv",
        "├── usb_breath_led-bom.csv",
        "├── usb_breath_led.step",
        "└── README.txt",
    ), 22)
    box(d, (1030, 280, 1800, 770))
    d.text((1060, 306), "解压后逐项核对", font=font(30, "bold"), fill=ORANGE)
    for i, line in enumerate((
        "层数与叠层一致",
        "钻孔与 Gerber 对齐",
        "坐标与钻孔同一原点",
        "BOM 位号、数量一致",
        "STEP 板厚、外形一致",
        "文件名不含空格、中文与特殊字符",
    )):
        d.text((1060, 370 + i * 58), "□  " + line, font=font(26), fill=INK)
    note(d, "记录版本与责任人", "kicad-cli 版本、工程 commit、导出日期与操作者随包归档。")
    return img


# Each scene owns its cues. Moving or adding a cue cannot leave a stale scene boundary.
SCENES = (
    (package, (
        "制造包不是一张图，而是四类文件：裸板、钻孔、贴装和交接说明。",
        "Gerber 画每层几何，钻孔给孔位孔径；板厂用这两套做裸板。",
        "贴片要坐标和 BOM，结构检查要 STEP；委托组装时，坐标和 BOM 才算必需。",
        "可选文件只在工厂明确要求时加入；多给不会更专业，只会增加误读。",
    )),
    (gerber, (
        "Gerber 一层一个文件：铜、阻焊、丝印、板框；层名要能自解释。",
        "命令里显式列层，加去丝印压盘和重填铜的选项，不要默认全导。",
        "共用 drill/place 原点，Gerber、钻孔和坐标才会指向同一个基准。",
        "导出后用 Gerber Viewer 叠层，查镜像、阻焊开窗、板框闭合和丝印压盘。",
    )),
    (drill, (
        "钻孔也要同一个原点。先在板里放置 Drill/Place File Origin，放到基准点并保存。",
        "命令行用 drill-origin plot；absolute 是页面左上角，混用就得到两套坐标。",
        "核对单位、槽孔和 PTH/NPTH；生成孔位图只供人看，不能替代机钻数据。",
        "把钻孔图叠到铜层，抽一个孔确认落在焊盘中心，再记录原点。",
    )),
    (pos, (
        "坐标导出位号、值、封装、X/Y、旋转和面别；默认是封装锚点，不自动算质心。",
        "CSV 的 Y 与 PCB 内部坐标反向；底层 X 是否镜像，按组装厂模板确认。",
        "旋转角、pin 1 和连接器方向，首件必须拿坐标文件和实物对照。",
        "BOM 的数量字段写 QUANTITY，Qty 只是显示标签；位号不要带空格。",
    )),
    (bottom, (
        "底层角度对不上，先别套网上的修正公式；这个插件案例仍未解决。",
        "只有一个位号偏，查封装锚点与贴装中心；两个参照同向偏，查 POS 原点。",
        "偏差随距离变大，查单位和比例；只有底层 X 镜像，查底面坐标约定。",
        "中心对齐但方向错，查角度视角和器件方向；预览与工程师视图冲突就暂停下单。",
    )),
    (jobset, (
        "Jobset 把 Gerber、钻孔、坐标、BOM 和 STEP 的输出参数存进一个文件。",
        "运行时不写 output 就跑全部 destination；写了选的是描述或 ID，不是目录。",
        "任一 destination 失败会返回非零；DRC 违规仍可能发布输出。",
        "CI 必须检查退出码；要严格 fail-fast，就按 destination 分别运行。",
    )),
    (packing, (
        "每次发板从空目录开始；旧层、旧钻孔和调试文件不要混进压缩包。",
        "目录按 gerbers、钻孔、坐标、BOM、STEP 和 README 分开；文件名不含空格和中文。",
        "解压后逐项核对层数、钻孔对齐、坐标原点、BOM 位号和 STEP 外形。",
        "记录 kicad-cli 版本、工程 commit、导出日期和操作者；下一章进入打样与组装。",
    )),
)


def draw_title() -> Image.Image:
    img, d = base("第 10 章", "KiCad 10 · 从入门到精通")
    d.text((110, 322), "输出制造文件", font=font(96, "bold"), fill=INK)
    d.text((120, 492), "让工厂读同一套原点", font=font(57, "bold"), fill=ORANGE)
    d.text((120, 624), "Gerber · 钻孔 · 坐标 · BOM", font=font(36), fill=MUTED)
    d.text((120, 911), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    return img


def draw_end() -> Image.Image:
    img, d = base("一套原点，一套文件", "第 10 章 · 输出制造文件")
    d.text((120, 375), "Gerber、钻孔与坐标对齐；BOM 和 README 同版本归档。", font=font(39), fill=INK)
    d.text((120, 571), "下一章：打样与组装", font=font(58, "bold"), fill=ORANGE)
    d.text((120, 698), "下单选项 · 拼板 · 首件验收", font=font(36), fill=MUTED)
    d.text((120, 911), "小电讲电路 · KiCad 10 从入门到精通", font=font(26), fill=MUTED)
    return img


def draw_covers() -> None:
    img = draw_title()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1632, 96, 1800, 160), radius=16, outline=ORANGE, width=4)
    d.text((1654, 105), "EP.10", font=font(33, "bold"), fill=ORANGE)
    d.text((1060, 182), "发板前，把文件对齐", font=font(34, "bold"), fill=ORANGE)
    for i, (name, detail) in enumerate((
        ("文件地图", "必需与可选分开"),
        ("Gerber 与钻孔", "逐层导出，共用原点"),
        ("坐标与 BOM", "锚点、Y 反向、角度"),
        ("Jobset", "参数固化，检查退出码"),
        ("打包自检", "从空目录重新导出"),
    ), 1):
        y = 240 + (i - 1) * 136
        box(d, (1060, y, 1800, y + 114))
        d.text((1082, y + 15), f"{i:02}", font=font(28, "bold"), fill=ORANGE)
        d.text((1152, y + 12), name, font=font(30, "bold"), fill=INK)
        d.text((1152, y + 60), detail, font=font(23), fill=MUTED)
    img.save(DIST / "ch10-bilibili-cover.png")
    cover = Image.new("RGB", (1200, 900), PAPER)
    cover.paste(img.resize((1200, 675), Image.Resampling.LANCZOS), (0, 112))
    cover.save(DIST / "ch10-bilibili-cover-4x3.png")


def run(*cmd: str, **kwargs) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, text=True, encoding="utf-8", errors="replace", **kwargs)


def ffmpeg(*args: str) -> None:
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args)


def cue_audio(text: str, audio: Path) -> Path:
    key = hashlib.sha256(f"{VOICE}\0{RATE}\0{SR}\0{text}".encode()).hexdigest()
    path = audio / f"{key}.wav"
    if path.exists():
        return path
    with tempfile.TemporaryDirectory(dir=audio) as temp:
        mp3, wav = Path(temp) / "cue.mp3", Path(temp) / "cue.wav"
        cmd = ("edge-tts", "--voice", VOICE, f"--rate={RATE}", "--no-progress",
               "--text", text, "--write-media", str(mp3))
        for attempt in range(2):
            try:
                run(*cmd, timeout=45, stdout=subprocess.DEVNULL)
                break
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if attempt:
                    raise
                time.sleep(4)
        ffmpeg("-i", str(mp3), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav))
        with wave.open(str(wav), "rb") as w:
            if not w.getnframes():
                raise ValueError(f"Empty narration: {text}")
        wav.replace(path)
    return path


def build_audio(audio: Path, narration: Path) -> list[dict]:
    audio.mkdir(exist_ok=True)
    cues = []
    with wave.open(str(narration), "wb") as out:
        out.setparams((1, 2, SR, 0, "NONE", "not compressed"))
        out.writeframesraw(bytes(LEAD * 2))
        cursor = LEAD
        gap = bytes(GAP * 2)
        for draw, lines in SCENES:
            for text in lines:
                if cues:
                    out.writeframesraw(gap)
                    cursor += GAP
                path = cue_audio(text, audio)
                with wave.open(str(path), "rb") as w:
                    frames = w.getnframes()
                    out.writeframesraw(w.readframes(frames))
                cues.append(dict(scene=draw.__name__, text=text, start=cursor, end=cursor + frames, audio=path.name))
                cursor += frames
        out.writeframesraw(bytes(TAIL * 2))
    return cues


def ass_time(samples: int) -> str:
    ticks = (samples + SR // 200) // (SR // 100)
    minutes, seconds = divmod(ticks, 6000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds // 100:02}.{seconds % 100:02}"


KEYWORDS = re.compile(
    r"kicad-cli|Gerber|钻孔|坐标|BOM|Jobset|QUANTITY|drill/place|原点|destination|plot|absolute|STEP|README"
)


def build_captions(cues: list[dict], path: Path) -> float:
    header = r"""[Script Info]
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
    max_width = 0.0
    for cue in cues:
        text = cue["text"]
        width = font(34, "bold").getlength(text) + 0.4 * len(text)
        if width > 1824:
            raise ValueError(f"Caption too wide ({width:.1f} px): {text}")
        max_width = max(max_width, width)
        styled = KEYWORDS.sub(lambda m: r"{\c&HB45309&}" + m[0] + r"{\c&H262626&}", text)
        lines.append(f"Dialogue: 0,{ass_time(cue['start'])},{ass_time(cue['end'])},Cap,,0,0,0,,"
                     + r"{\an5\pos(960,1028)}" + styled)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return max_width


def frame_at(samples: int) -> int:
    return (samples * FPS + SR - 1) // SR


def timeline(cues: list[dict]) -> list[tuple[str, int, int]]:
    starts = [("title", 0)]
    for cue in cues:
        if cue["scene"] != starts[-1][0]:
            starts.append((cue["scene"], frame_at(cue["start"])))
    starts.append(("end", frame_at(cues[-1]["end"] + GAP)))
    ends = [start for _, start in starts[1:]] + [frame_at(cues[-1]["end"] + TAIL)]
    return [(name, start, end) for (name, start), end in zip(starts, ends, strict=True)]


def mix_audio(narration: Path, total: float) -> Path:
    pre, out = WORK / "mix-pre.wav", WORK / "mix.wav"
    bgm = ROOT / ".tmp" / "bili" / "background.wav"
    ffmpeg("-i", str(narration), "-stream_loop", "-1", "-i", str(bgm), "-filter_complex",
           f"[1:a]atrim=duration={total:.3f},volume=-20dB,afade=t=in:d=1.5,"
           f"afade=t=out:st={total - 4:.3f}:d=4[m];"
           "[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0",
           "-ar", str(SR), "-ac", "2", str(pre))
    target = "loudnorm=I=-16:TP=-1.5:LRA=11"
    log = run("ffmpeg", "-hide_banner", "-nostats", "-i", str(pre), "-af",
              target + ":print_format=json", "-f", "null", "-", capture_output=True).stderr
    m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    ffmpeg("-i", str(pre), "-af", target + f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
           f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
           f":offset={m['target_offset']}:linear=true", "-ar", str(SR), "-ac", "2", str(out))
    return out


def render(ranges: list[tuple[str, int, int]], art: Path, captions: Path, mix: Path,
           out: Path, crf: str, aac: str) -> None:
    segments = WORK / "segments"
    segments.mkdir(exist_ok=True)
    files = []
    for scene, start, end in ranges:
        frames = end - start
        image = art / f"{scene}.png"
        clip = segments / f"{scene}.mp4"
        if scene in ("title", "end"):
            effect = f"loop=loop={frames - 1}:size=1:start=0"
        else:
            effect = (f"scale=2112:1188,zoompan=z='1+0.025*on/{frames}':"
                      "x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':"
                      f"d={frames}:s=1920x1080:fps={FPS}")
        ffmpeg("-framerate", str(FPS), "-i", str(image), "-vf", effect + ",format=yuv420p",
               "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", str(clip))
        files.append(f"file '{clip.name}'")
    playlist = segments / "segments.txt"
    playlist.write_text("\n".join(files) + "\n", encoding="utf-8")
    # Relative paths avoid drive-letter escaping in libass; run from the work directory.
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        staged = Path(temp) / out.name
        run("ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-f", "concat", "-safe", "0", "-i", str(playlist), "-i", str(mix),
            "-vf", f"setpts=N/({FPS}*TB),ass={captions.name}", "-r", str(FPS),
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
            "-preset", "medium", "-crf", crf, "-c:a", "aac", "-b:a", aac,
            "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", str(staged), cwd=WORK)
        staged.replace(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--crf", default="14")
    parser.add_argument("--aac", default="256k")
    args = parser.parse_args()
    art = WORK / "art"
    art.mkdir(parents=True, exist_ok=True)
    DIST.mkdir(parents=True, exist_ok=True)
    draw_title().save(art / "title.png")
    for draw, _ in SCENES:
        draw().save(art / f"{draw.__name__}.png")
    draw_end().save(art / "end.png")
    draw_covers()
    narration = WORK / "narration.wav"
    cues = build_audio(WORK / "audio", narration)
    captions = WORK / "captions.ass"
    max_width = build_captions(cues, captions)
    ranges = timeline(cues)
    total = (cues[-1]["end"] + TAIL) / SR
    (WORK / "timeline.json").write_text(json.dumps({
        "sample_rate": SR, "fps": FPS, "caption_max_px": max_width,
        "cues": cues, "scenes": ranges,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"total={total:.3f}s cues={len(cues)} max_caption={max_width:.1f}px", flush=True)
    if args.render:
        render(ranges, art, captions, mix_audio(narration, total), args.out, args.crf, args.aac)
        print(f"OUTPUT={args.out}", flush=True)


if __name__ == "__main__":
    main()
