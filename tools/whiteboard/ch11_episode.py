#!/usr/bin/env python3
"""Build the chapter 11 narrated whiteboard episode and Bilibili covers."""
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
WORK = ROOT / ".tmp" / "ch11"
DIST = ROOT / "yuyu-book" / "dist"
OUT = DIST / "ch11-bilibili-master.mp4"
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


def order() -> Image.Image:
    img, d = base("打样订单：每个选项都要有依据", "第 11 章 · 打样与组装")
    cards = (
        ("层数", "2 / 4 / 6", "布线密度、阻抗、EMC"),
        ("板厚", "1.6 mm", "结构、连接器、外壳"),
        ("铜厚", "1 oz / 2 oz", "电流、散热"),
        ("表面处理", "喷锡 / 沉金", "焊接、存储、细间距"),
    )
    for i, (name, value, basis) in enumerate(cards):
        x, y = 120 + (i % 2) * 860, 280 + (i // 2) * 230
        box(d, (x, y, x + 820, y + 196))
        d.text((x + 30, y + 24), name, font=font(36, "bold"), fill=INK)
        d.text((x + 30, y + 82), value, font=font(31, "bold"), fill=ORANGE)
        d.text((x + 30, y + 140), basis, font=font(25), fill=MUTED)
    note(d, "选项要能回到设计", "层数、板厚、铜厚、表面处理都不是默认值；写清依据，工厂才能复核。")
    return img


def assembly() -> Image.Image:
    img, d = base("板厂和组装厂：两张能力表", "第 11 章 · 同一版本，三份文件")
    left = ("层数、板厚、铜厚", "孔径、线宽、间距", "阻焊、表面处理", "拼板与工艺边")
    right = ("BOM、坐标、钢网", "封装与器件方向", "贴片、回流、测试", "首件与验收标准")
    for x, heading, lines, color in (
        (120, "板厂关心", left, BLUE),
        (960, "组装厂关心", right, ORANGE),
    ):
        box(d, (x, 280, x + 840, 660))
        d.text((x + 30, 306), heading, font=font(34, "bold"), fill=color)
        for i, line in enumerate(lines):
            d.text((x + 30, 384 + i * 62), "· " + line, font=font(27), fill=INK)
    d.text((120, 700), "三份文件对同一版本", font=font(32, "bold"), fill=ORANGE)
    for i, label in enumerate(("BOM", "坐标 CPL", "Gerber + 钻孔")):
        x = 560 + i * 300
        d.rounded_rectangle((x, 692, x + 260, 744), radius=10, outline=ORANGE, width=3)
        d.text((x + 22, 700), label, font=font(26, "bold"), fill=ORANGE)
    note(d, "同一版本；坐标、Gerber、钻孔同原点",
         "BOM 与制造文件版本对不上，首件一定出问题；方向图写进 fab/README.txt。")
    return img


def stencil() -> Image.Image:
    img, d = base("钢网与锡膏：先把锡量管住", "第 11 章 · 开口、厚度、锡粉")
    box(d, (120, 280, 960, 770))
    d.text((150, 306), "钢网开口与焊盘", font=font(30, "bold"), fill=ORANGE)
    d.rectangle((190, 520, 900, 660), fill=(250, 242, 228), outline=INK, width=4)
    for i in range(4):
        x = 250 + i * 150
        d.rectangle((x, 555, x + 92, 625), fill=(205, 170, 120), outline=INK, width=3)
        d.rectangle((x + 9, 564, x + 83, 616), fill=(120, 150, 90))
    d.rectangle((190, 455, 900, 505), fill=(150, 150, 145), outline=INK, width=3)
    for x in (270, 420, 570, 720):
        d.rectangle((x, 455, x + 52, 505), fill=PAPER, outline=INK, width=2)
    d.text((190, 390), "钢网", font=font(25, "bold"), fill=BLUE)
    d.line((242, 678, 270, 622), fill=GREEN, width=2)
    d.text((190, 680), "锡膏", font=font(25, "bold"), fill=GREEN)
    d.line((750, 678, 750, 628), fill=MUTED, width=2)
    d.text((690, 680), "焊盘", font=font(25), fill=INK)
    d.text((150, 726), "开口略缩 / 大焊盘分割", font=font(24), fill=MUTED)
    specs = (
        ("厚度", "0.10–0.15 mm", "按间距与锡量定"),
        ("开口", "细间距略缩", "大焊盘、散热盘分区"),
        ("锡粉", "Type 4 / 5", "间距越细，锡粉越小"),
    )
    for i, (head, value, detail) in enumerate(specs):
        y = 300 + i * 150
        box(d, (1000, y, 1800, y + 120))
        d.text((1024, y + 14), head, font=font(28, "bold"), fill=BLUE)
        d.text((1180, y + 12), value, font=font(30, "bold"), fill=ORANGE)
        d.text((1180, y + 64), detail, font=font(23), fill=MUTED)
    note(d, "QFN 中心焊盘要分区", "开口、厚度和锡膏类型一起决定锡量；手焊可以不用钢网，但一致性要另想办法。")
    return img


def process() -> Image.Image:
    img, d = base("组装流程：每段都留参数", "第 11 章 · 印刷 → 贴片 → 回流 → 检验")
    steps = (
        ("01", "印刷", "钢网对齐\n锡膏均匀"),
        ("02", "贴片", "坐标放置\n极性与 pin 1"),
        ("03", "回流", "按锡膏曲线\n预热/保温/回流"),
        ("04", "检验", "目视/AOI/X-ray\n按需组合"),
        ("05", "测试", "上电、功能\n编程与记录"),
    )
    for i, (num, name, detail) in enumerate(steps):
        x = 120 + i * 336
        box(d, (x, 320, x + 300, 560))
        d.text((x + 22, 338), num, font=font(24, "bold"), fill=ORANGE)
        d.text((x + 22, 382), name, font=font(36, "bold"), fill=INK)
        for j, line in enumerate(detail.split("\n")):
            d.text((x + 22, 452 + j * 34), line, font=font(23), fill=MUTED)
        if i < 4:
            d.line((x + 306, 440, x + 330, 440), fill=ORANGE, width=5)
            d.polygon(((x + 330, 440), (x + 316, 431), (x + 316, 449)), fill=ORANGE)
    box(d, (120, 610, 1800, 760), (233, 220, 196))
    d.text((148, 626), "湿敏器件（MSL）", font=font(28, "bold"), fill=RED)
    d.text((148, 674), "拆封前看 MSL 等级与湿度指示卡；受潮按数据手册烘烤，别用家用烤箱猜温度。", font=font(25), fill=INK)
    d.text((148, 718), "卷带/托盘能否烘烤以厂商说明为准，批次与拆封时间一起留档。", font=font(24), fill=MUTED)
    note(d, "批次与参数一起留档", "钢网编号、锡膏批次、回流曲线、首件记录；出问题才能回查。")
    return img


def profile() -> Image.Image:
    img, d = base("回流曲线：四段各有目的", "第 11 章 · 按锡膏资料，不靠猜")
    box(d, (120, 280, 1080, 770))
    x0, y0, x1, y1 = 210, 700, 1020, 350
    d.line((x0, y1, x0, y0), fill=INK, width=3)
    d.line((x0, y0, x1, y0), fill=INK, width=3)
    pts = ((210, 700), (330, 560), (470, 535), (620, 390), (700, 380), (820, 500), (1020, 660))
    for a, b in zip(pts, pts[1:]):
        d.line((a[0], a[1], b[0], b[1]), fill=ORANGE, width=6)
    for x, label in ((270, "预热"), (470, "保温"), (660, "回流"), (900, "冷却")):
        d.text((x - 28, 330), label, font=font(24, "bold"), fill=BLUE)
    d.text((760, 720), "时间", font=font(22), fill=MUTED)
    d.text((150, 380), "温度", font=font(22), fill=MUTED)
    lines = (
        ("预热", "缓慢升温，激活助焊剂"),
        ("保温", "板面均衡，减少热冲击"),
        ("回流", "超过熔点，形成焊点"),
        ("冷却", "控制晶粒，避免脆裂"),
    )
    for i, (head, body) in enumerate(lines):
        y = 310 + i * 108
        d.text((1130, y), head, font=font(28, "bold"), fill=ORANGE if i != 3 else BLUE)
        d.text((1230, y + 2), body, font=font(24), fill=INK)
    note(d, "曲线按锡膏和器件资料", "没有测温板，至少按厂商推荐值设置；不要用烤箱最高温代替曲线。")
    return img


def first() -> Image.Image:
    img, d = base("首件检查：上电前先排雷", "第 11 章 · 目视、三用表、限流电源")
    box(d, (120, 280, 1130, 770))
    d.text((150, 304), "首件清单", font=font(30, "bold"), fill=ORANGE)
    items = (
        "板框、孔位与 Gerber 一致",
        "器件方向、极性、pin 1",
        "连锡、空焊、偏位、异物",
        "阻焊、丝印、铜皮划伤",
        "连接器方向与装配高度",
        "二维码/批次可追溯",
        "电源对地阻值有基线",
        "限流上电，记录电压电流",
    )
    for i, item in enumerate(items):
        y = 360 + i * 48
        d.text((154, y), "□", font=font(25, "bold"), fill=ORANGE)
        d.text((196, y), item, font=font(25), fill=INK)
    box(d, (1170, 280, 1800, 770))
    d.text((1198, 304), "上电前：三用表", font=font(29, "bold"), fill=RED)
    for i, line in enumerate((
        "VBUS、+5V、+3V3 对 GND",
        "查是否持续低阻，记录读数",
        "保险丝/0 Ω 是否连通",
        "每个电源测试点留基线",
        "所有 IC 的 pin 1",
        "连接器是否装反/偏位",
    )):
        d.text((1198, 366 + i * 50), "· " + line, font=font(24), fill=INK)
    d.line((1198, 690, 1770, 690), fill=LINE, width=2)
    d.text((1198, 708), "首次上电：限流 50–100 mA", font=font(25, "bold"), fill=ORANGE)
    note(d, "记录基线，不靠感觉", "阻值、电压、电流写进首件记录；没有基线，返修只能猜。")
    return img


def panel() -> Image.Image:
    img, d = base("小批量拼板：先验证，再复制", "第 11 章 · 工艺边、基准点、重跑 DRC")
    box(d, (120, 280, 900, 770))
    d.rectangle((180, 360, 840, 700), fill=(250, 242, 228), outline=INK, width=4)
    d.rectangle((180, 360, 840, 402), fill=(225, 210, 185), outline=INK, width=2)
    d.rectangle((180, 658, 840, 700), fill=(225, 210, 185), outline=INK, width=2)
    for row in range(2):
        for col in range(2):
            x, y = 250 + col * 280, 430 + row * 120
            d.rectangle((x, y, x + 220, y + 90), fill=PAPER, outline=INK, width=2)
            d.text((x + 12, y + 10), "小板", font=font(20), fill=MUTED)
    for x in (520,):
        d.line((x, 402, x, 658), fill=RED, width=2)
    for y in (545,):
        d.line((180, y, 840, y), fill=RED, width=2)
    for x, y in ((205, 375), (815, 375), (205, 680), (815, 680)):
        d.ellipse((x - 8, y - 8, x + 8, y + 8), outline=BLUE, width=3)
    d.text((180, 310), "工艺边 + 阵列 + 基准点", font=font(27, "bold"), fill=ORANGE)
    d.text((500, 714), "分板线按工厂能力留铣刀路径", font=font(22), fill=MUTED)
    bullets = (
        ("工艺边", "给贴片机夹持与基准点"),
        ("阵列", "间距、铣刀路径先验证"),
        ("基准点", "放在工艺边，光学定位"),
        ("重跑 DRC", "板框和原点都变了"),
    )
    for i, (head, body) in enumerate(bullets):
        y = 300 + i * 118
        d.text((950, y), head, font=font(28, "bold"), fill=ORANGE)
        d.text((950, y + 42), body, font=font(24), fill=INK)
    note(d, "拼板不是复制粘贴", "先用废板验证间距、铣刀路径和分板毛刺；第一版先验证设计，再优化成本。")
    return img


# Each scene owns its cues. Moving or adding a cue cannot leave a stale scene boundary.
SCENES = (
    (order, (
        "打样订单不是填空题；每个选项都要能回到设计依据。",
        "层数看布线密度、阻抗和 EMC；板厚看结构、连接器和外壳。",
        "铜厚看电流和散热；表面处理看焊接、存储和器件间距。",
        "教学板用无铅喷锡；细间距器件要与组装厂确认是否改沉金。",
    )),
    (assembly, (
        "板厂和组装厂常常是两家；即使同一平台下单，也要分开确认能力。",
        "板厂关心层数、板厚、孔径、线宽、阻焊、表面处理和拼板。",
        "组装厂关心 BOM、坐标、钢网、封装、贴片方向和测试要求。",
        "BOM、坐标、Gerber 与钻孔必须同一版本；坐标、Gerber 与钻孔还要同一原点和单位。",
    )),
    (stencil, (
        "贴片需要钢网；开口通常跟焊盘一致，但会按工艺调整。",
        "细间距开口略缩，减少连锡；大焊盘和散热焊盘分割，控制锡量。",
        "钢网厚度常见 0.10 到 0.15 毫米；细间距锡膏用更细的 Type 4 或 5。",
        "手焊可以不用钢网；QFN 和 DFN 想保证一致性，还是要把钢网和锡膏定下来。",
    )),
    (process, (
        "组装流程是印刷、贴片、回流、检验、测试，再分板、清洗和包装。",
        "印刷先看钢网对齐和锡膏厚度；贴片按坐标放器件，盯住极性和 pin 1。",
        "回流按锡膏曲线走；检验按需用目视、AOI 或 X-ray，测试再上电。",
        "湿敏器件拆封前看 MSL 和湿度指示卡；受潮就按数据手册烘烤，别用家用烤箱猜。",
    )),
    (profile, (
        "回流曲线一般分预热、保温、回流和冷却四段，每段都有目的。",
        "预热缓慢升温，激活助焊剂；保温让板面温度均衡，减少热冲击。",
        "回流区超过熔点形成焊点；冷却控制晶粒，避免焊点脆裂。",
        "不要拿烤箱最高温当曲线；按锡膏厂商推荐值设置，再用测温板验证。",
    )),
    (first, (
        "首件不是随便看一眼；要按清单核对板框、孔位、方向、极性和焊点。",
        "上电前用三用表查 VBUS、+5V、+3V3 对地电阻，记录基线。",
        "再查保险丝或零欧电阻是否连通，所有 IC 的 pin 1 和连接器方向。",
        "第一次上电用限流电源，先设 50 到 100 毫安，电压从零慢慢升到额定值。",
    )),
    (panel, (
        "小批量可以用拼板提高效率；工艺边、阵列、基准点和分板方式要一起设计。",
        "V-Cut 或邮票孔按工厂能力选；阵列之间留铣刀路径，基准点放在工艺边。",
        "拼板改了板框和原点，必须重新跑 DRC，不能沿用单板报告。",
        "先用废板验证间距、铣刀路径和分板毛刺；第一版先验证设计，再优化成本。",
    )),
)


def draw_title() -> Image.Image:
    img, d = base("第 11 章", "KiCad 10 · 从入门到精通")
    d.text((110, 322), "打样与组装", font=font(96, "bold"), fill=INK)
    d.text((120, 492), "从下单到首件验证", font=font(57, "bold"), fill=ORANGE)
    d.text((120, 624), "打样 · 钢网 · 回流 · 首件", font=font(36), fill=MUTED)
    d.text((120, 911), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    return img


def draw_end() -> Image.Image:
    img, d = base("先验证，再优化", "第 11 章 · 打样与组装")
    d.text((120, 375), "订单、钢网、回流和首件都留下参数与记录。", font=font(39), fill=INK)
    d.text((120, 571), "下一章：焊接调试与返修", font=font(58, "bold"), fill=ORANGE)
    d.text((120, 698), "限流上电 · 查电源轨 · 首件记录", font=font(36), fill=MUTED)
    d.text((120, 911), "小电讲电路 · KiCad 10 从入门到精通", font=font(26), fill=MUTED)
    return img


def draw_covers() -> None:
    img = draw_title()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1632, 96, 1800, 160), radius=16, outline=ORANGE, width=4)
    d.text((1654, 105), "EP.11", font=font(33, "bold"), fill=ORANGE)
    d.text((1060, 182), "打样不是下单就完事", font=font(34, "bold"), fill=ORANGE)
    for i, (name, detail) in enumerate((
        ("两张能力表", "板厂与组装厂分开确认"),
        ("三份文件", "BOM、坐标、Gerber 同版本"),
        ("钢网与锡膏", "开口、厚度、锡粉"),
        ("回流曲线", "按资料设置，测温板验证"),
        ("首件检查", "三用表 + 限流上电"),
    ), 1):
        y = 240 + (i - 1) * 136
        box(d, (1060, y, 1800, y + 114))
        d.text((1082, y + 15), f"{i:02}", font=font(28, "bold"), fill=ORANGE)
        d.text((1152, y + 12), name, font=font(30, "bold"), fill=INK)
        d.text((1152, y + 60), detail, font=font(23), fill=MUTED)
    img.save(DIST / "ch11-bilibili-cover.png")
    cover = Image.new("RGB", (1200, 900), PAPER)
    cover.paste(img.resize((1200, 675), Image.Resampling.LANCZOS), (0, 112))
    cover.save(DIST / "ch11-bilibili-cover-4x3.png")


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
    r"打样|组装|钢网|锡膏|回流|首件|拼板|BOM|坐标|Gerber|MSL|DRC|V-Cut|pin 1|"
    r"三用表|限流|工艺边|基准点|沉金|喷锡|Type 4|QFN|DFN|AOI|X-ray"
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
