#!/usr/bin/env python3
"""Build the chapter 9 narrated whiteboard episode and Bilibili covers."""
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
WORK = ROOT / ".tmp" / "ch09"
DIST = ROOT / "yuyu-book" / "dist"
OUT = DIST / "ch09-bilibili-master.mp4"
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


def gates() -> Image.Image:
    img, d = base("发板前，过三道门", "第 9 章 · DRC 与可制造性")
    for i, (name, question, detail, accent) in enumerate((
        ("DRC", "符合已配置规则？", ("检查几何与网表连通性", "可自动化，用报告与退出码"), ORANGE),
        ("电气确认", "电路接得对？", ("核对器件值、引脚与极性", "查回流；上电后再实测"), BLUE),
        ("工厂能力", "这家工厂做得稳？", ("核对孔径、线宽与工艺余量", "以板厂、组装厂确认值为准"), GREEN),
    )):
        x = 120 + 570 * i
        box(d, (x, 300, x + 540, 750))
        d.text((x + 33, 327), f"0{i + 1}", font=font(39, "bold"), fill=accent)
        d.line((x + 34, 416, x + 506, 416), fill=accent, width=4)
        d.text((x + 33, 447), name, font=font(49, "bold"), fill=INK)
        d.text((x + 34, 536), question, font=font(31, "bold"), fill=accent)
        for j, line in enumerate(detail):
            d.text((x + 34, 620 + j * 44), line, font=font(25), fill=MUTED)
    note(d, "三道门独立", "DRC 零错误，不能代替人工电气走查，也不能代替工厂确认。")
    return img


def report() -> Image.Image:
    img, d = base("读报告：规则、对象、数值、位置", "第 9 章 · 读懂一条 DRC 违规")
    box(d, (120, 280, 1130, 770))
    d.text((150, 306), "报告示意 · 同一条 Clearance 违规", font=font(28, "bold"), fill=ORANGE)
    for i, (label, value) in enumerate((
        ("规则", "Clearance  ·  铜间距"),
        ("对象", "F.Cu 的 GND 走线 / J1 的 1 号焊盘"),
        ("数值", "实测 0.15 mm  <  要求 0.20 mm"),
        ("位置", "F.Cu · 在报告中双击定位到板图"),
    )):
        y = 385 + 88 * i
        d.line((150, y - 12, 1100, y - 12), fill=LINE, width=2)
        d.text((150, y), label, font=font(28, "bold"), fill=BLUE)
        d.text((305, y), value, font=font(27), fill=RED if i == 2 else INK)
    box(d, (1170, 280, 1800, 770))
    d.text((1200, 306), "报告状态", font=font(28, "bold"), fill=ORANGE)
    for i, (name, role, color) in enumerate((
        ("Error", "违反硬规则，修正后重跑", RED),
        ("Warning", "逐条判断，留下依据", ORANGE),
        ("Exclusion", "默认视图可隐藏，保留复核理由", BLUE),
    )):
        y = 381 + i * 113
        d.text((1200, y), name, font=font(31, "bold"), fill=color)
        d.text((1200, y + 46), role, font=font(25), fill=INK)
    note(d, "Violations 为 0，也要查看 Unconnected Items", "检查 Ignored Tests；随项目运行并启用一致性检查时，再查看 Schematic Parity。")
    return img


def repair() -> Image.Image:
    img, d = base("线宽违规：改几何，不是改计数", "第 9 章 · 从故意违规到修复")
    for i, (label, width, pixels, color) in enumerate((
        ("01  改窄后跑 DRC", "0.10 mm  <  0.15 mm", 16, RED),
        ("02  改回、按 B、再跑", "0.20 mm  ≥  0.15 mm", 32, GREEN),
    )):
        x = 120 + i * 860
        box(d, (x, 288, x + 820, 762))
        d.text((x + 28, 314), label, font=font(34, "bold"), fill=color)
        d.line((x + 140, 494, x + 685, 494), fill=color, width=pixels)
        for cx in (x + 140, x + 685):
            d.ellipse((cx - 42, 452, cx + 42, 536), outline=color, width=8)
        d.text((x + 28, 603), width, font=font(45, "bold"), fill=color)
        d.text((x + 30, 684), "Track width 违规" if i == 0 else "该违规消失，保存报告", font=font(27), fill=INK)
    note(d, "前提：在 Board Setup → Constraints 设板级最小线宽 0.15 mm", "网类的 0.20 mm 是布线优选值。排除不会改变线宽，合理例外要写明理由。")
    return img


def cli() -> Image.Image:
    img, d = base("命令行 DRC：先检查，再导出", "第 9 章 · 把规则检查接进自动化")
    box(d, (120, 284, 1110, 768), INK)
    d.text((150, 315), "kicad-cli · PCB DRC", font=font(27, "bold"), fill=(243, 185, 115))
    command = (
        "kicad-cli pcb drc usb_breath_led.kicad_pcb \\",
        "  --output drc.rpt \\", "  --severity-all \\", "  --refill-zones \\",
        "  --schematic-parity \\", "  --exit-code-violations",
    )
    for i, line in enumerate(command):
        d.text((150, 385 + i * 52), line, font=font(29, "mono"), fill=CARD)
    box(d, (1150, 284, 1800, 768))
    for i, (head, body, color) in enumerate((
        ("0  ·  规则通过", "仅指已配置规则，不替代电气确认", GREEN),
        ("5  ·  有违规", "启用 --exit-code-violations 时", RED),
        ("运行失败  ·  另行处理", "参数、文件、规则语法错误不是通过", ORANGE),
    )):
        y = 325 + i * 143
        d.text((1179, y), head, font=font(32, "bold"), fill=color)
        d.text((1179, y + 58), body, font=font(25), fill=INK)
    note(d, "流水线：ERC → DRC → 制造文件", "先重填铺铜再检查；加 --format json 可生成脚本可读的报告。")
    return img


def dfm() -> Image.Image:
    img, d = base("DFM：工艺限值先向工厂确认", "第 9 章 · 设计留余量，不贴极限")
    for xy in ((120, 280, 760, 766), (790, 280, 1310, 766), (1340, 280, 1800, 766)):
        box(d, xy)
    d.text((150, 306), "环宽", font=font(34, "bold"), fill=ORANGE)
    d.ellipse((177, 420, 397, 640), fill=(228, 176, 100), outline=ORANGE, width=3)
    d.ellipse((232, 475, 342, 585), fill=PAPER, outline=INK, width=3)
    d.line((343, 530, 395, 530), fill=RED, width=5)
    d.line((343, 517, 343, 543), fill=RED, width=4)
    d.line((395, 517, 395, 543), fill=RED, width=4)
    d.text((425, 453), "焊盘 Ø 0.60 mm", font=font(25), fill=INK)
    d.text((425, 502), "钻孔 Ø 0.30 mm", font=font(25), fill=INK)
    d.text((425, 551), "环宽 0.15 mm", font=font(26, "bold"), fill=RED)
    d.text((151, 685), "环宽 =（焊盘直径 − 孔径）÷ 2", font=font(26), fill=INK)
    d.text((820, 306), "阻焊桥", font=font(34, "bold"), fill=ORANGE)
    d.rectangle((836, 411, 1264, 583), fill=(185, 211, 170), outline=GREEN, width=3)
    for x in (856, 1085):
        d.rectangle((x, 423, x + 159, 571), fill=PAPER, outline=GREEN, width=3)
        d.rectangle((x + 20, 443, x + 139, 551), fill=(228, 176, 100), outline=ORANGE, width=3)
    d.line((1017, 495, 1083, 495), fill=BLUE, width=5)
    d.line((1017, 482, 1017, 508), fill=BLUE, width=4)
    d.line((1083, 482, 1083, 508), fill=BLUE, width=4)
    d.text((820, 622), "细间距先问板厂是否合并开窗", font=font(23), fill=INK)
    d.text((820, 678), "再与组装厂核对钢网及锡膏", font=font(23, "bold"), fill=GREEN)
    d.text((1370, 306), "丝印与板边", font=font(34, "bold"), fill=ORANGE)
    for i, line in enumerate(("丝印避开焊盘", "及未盖油过孔", "核对孔到铜、铜到板边", "拼板工艺边和分板方式", "按产线要求确认")):
        d.text((1370, 402 + i * 62), line, font=font(26), fill=INK)
    note(d, "把确认值写进工程，DRC 才能检查", "例如还要确认线宽、间距、孔径和板边距；不要把示意尺寸当工厂承诺。")
    return img


def rules() -> Image.Image:
    img, d = base("把工厂要求写进 .kicad_dru", "第 9 章 · 以 J1 到板边至少 1 mm 为例")
    box(d, (120, 280, 1110, 763), INK)
    d.text((150, 311), "usb_breath_led.kicad_dru", font=font(30, "mono"), fill=(243, 185, 115))
    for i, line in enumerate((
        "(version 1)", "(rule \"J1 edge clearance\"",
        "  (constraint edge_clearance (min 1.0mm))",
        "  (condition \"A.Reference == 'J1'\"))",
    )):
        d.text((150, 406 + i * 69), line, font=font(31, "mono"), fill=CARD)
    box(d, (1150, 280, 1800, 763))
    for i, (label, text) in enumerate((
        ("01  写规则", "文本或图形编辑器写进同一文件"),
        ("02  查语法", "Check rule syntax"),
        ("03  验证命中", "在验证副本中移近 J1，重跑 DRC"),
    )):
        y = 317 + i * 147
        d.text((1180, y), label, font=font(33, "bold"), fill=BLUE)
        d.text((1180, y + 58), text, font=font(25), fill=INK)
    note(d, "语法通过，不等于规则命中", "让一处目标几何故意越界，确认 DRC 能报；规则随工程提交并注明依据。")
    return img


def checklist() -> Image.Image:
    img, d = base("发板前，逐项核对", "第 9 章 · 别让零错误替你签字")
    for i, (label, lines) in enumerate((
        ("ERC / DRC", "重填铺铜再跑；解释警告与排除项"),
        ("电气走查", "限流、按键极性、双 CC 下拉、回流"),
        ("原理图一致性", "核对封装、网络和参考号"),
        ("板框和孔", "板框闭合；安装孔、定位孔核对"),
        ("装配标记", "丝印避开焊盘，位号可读"),
        ("制造参数", "与已确认的工厂能力表逐项核对"),
    )):
        x, y = 120 + (i % 2) * 860, 280 + (i // 2) * 172
        box(d, (x, y, x + 820, y + 146))
        d.text((x + 28, y + 20), label, font=font(32, "bold"), fill=GREEN if i % 2 else ORANGE)
        d.text((x + 28, y + 78), lines, font=font(26), fill=INK)
    note(d, "三道门都过，再发板", "下一章：Gerber、钻孔、BOM 和坐标；打包前核对层、原点、单位。")
    return img


# Each scene owns its cues. Moving or adding a cue cannot leave a stale scene boundary.
SCENES = (
    (gates, (
        "发板前有三道门：DRC、电气确认、工厂能力；任何一道没过，都不该发板。",
        "DRC 只检查已配置的规则和连通性；电路接得对不对、工厂做不做得稳，要单独核对。",
    )),
    (report, (
        "读 DRC 报告，先抓四要素：规则、对象、数值、位置，再到板图定位。",
        "例如间距违规：顶层走线离 J1 的焊盘只有 0.15 毫米，规则要求 0.20 毫米。",
        "错误要修，警告要判断。合理例外写明理由并保留，排除不会改变几何事实。",
        "别只看违规标签。即使这里是零，未连接项里也可能还有一条飞线。",
    )),
    (repair, (
        "网类线宽是布线优选值，不是检查下限。先把板级最小线宽设为 0.15 毫米。",
        "把一段 0.20 毫米的线改成 0.10 毫米，重跑后报告应指出线宽低于下限。",
        "改回 0.20 毫米，按 B 重填铺铜，再跑 DRC；那条违规消失，才算修复。",
    )),
    (cli, (
        "命令行用 kicad-cli pcb drc；输出报告，并用重填选项先刷新铺铜。",
        "原理图一致性选项检查封装、网络和参考号；也可以输出 JSON 供脚本读取。",
        "启用违规退出码后，有违规返回 5；零只表示规则通过，工具运行失败另算。",
        "自动化按 ERC、DRC、制造文件的顺序跑；前面的检查失败，就别继续导出。",
    )),
    (dfm, (
        "可制造性问的是能不能稳定做出来。最小线宽、间距、孔径和板边距，都要跟工厂确认。",
        "环宽是焊盘直径减孔径，再除以二。零点六的盘配零点三的孔，环宽是零点一五毫米。",
        "阻焊桥太窄，板厂可能建议合并开窗；是否连锡，也取决于钢网、锡膏和装配工艺。",
        "丝印避开焊盘和未盖油过孔；批量拼板的工艺边与分板方式，按产线要求确认。",
    )),
    (rules, (
        "把工厂要求写进工程的自定义规则文件；文件以版本一开头。",
        "例如 J1 的焊盘到板边至少一毫米：先写约束，再用条件把对象限定在 J1。",
        "文本或图形编辑器写的是同一份规则。查完语法，还要做一次故意违规，确认能命中。",
        "规则随工程提交，并写明依据。别把示例里的尺寸直接当成你的板厂要求。",
    )),
    (checklist, (
        "发板前重填铺铜，跑 ERC 和 DRC，逐条解释警告与排除项。",
        "再人工核对限流电阻、按键低电平有效、两个 CC 各自下拉，以及参考面是否连续。",
        "确认板框、孔和丝印，制造参数逐项对上工厂能力表。三道门都过，再发板。",
        "下一章导出 Gerber、钻孔、BOM 和坐标；打包前核对层、原点、单位和清单。",
    )),
)


def draw_title() -> Image.Image:
    img, d = base("第 9 章", "KiCad 10 · 从入门到精通")
    d.text((110, 322), "DRC 与可制造性", font=font(96, "bold"), fill=INK)
    d.text((120, 492), "把错误拦在发板前", font=font(57, "bold"), fill=ORANGE)
    d.text((120, 624), "规则检查 · 电气走查 · 工厂能力", font=font(36), fill=MUTED)
    d.text((120, 911), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    return img


def draw_end() -> Image.Image:
    img, d = base("三道门都过，再发板", "第 9 章 · DRC 与可制造性")
    d.text((120, 375), "规则检查通过；电气走查有依据；工厂能力已确认。", font=font(39), fill=INK)
    d.text((120, 571), "下一章：导出制造文件", font=font(58, "bold"), fill=ORANGE)
    d.text((120, 698), "Gerber · 钻孔 · BOM · 坐标", font=font(36), fill=MUTED)
    d.text((120, 911), "小电讲电路 · KiCad 10 从入门到精通", font=font(26), fill=MUTED)
    return img


def draw_covers() -> None:
    img = draw_title()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1632, 96, 1800, 160), radius=16, outline=ORANGE, width=4)
    d.text((1654, 105), "EP.09", font=font(33, "bold"), fill=ORANGE)
    d.text((1060, 182), "发板前的三道门", font=font(34, "bold"), fill=ORANGE)
    for i, (name, detail) in enumerate((
        ("读 DRC 报告", "规则 / 对象 / 数值 / 位置"),
        ("电气走查", "限流、按键、CC 下拉与回流"),
        ("工厂能力", "环宽、阻焊桥与工艺余量"),
        ("自定义规则", "先查语法，再验证命中"),
        ("发板清单", "ERC → DRC → 制造文件"),
    ), 1):
        y = 240 + (i - 1) * 136
        box(d, (1060, y, 1800, y + 114))
        d.text((1082, y + 15), f"{i:02}", font=font(28, "bold"), fill=ORANGE)
        d.text((1152, y + 12), name, font=font(30, "bold"), fill=INK)
        d.text((1152, y + 60), detail, font=font(23), fill=MUTED)
    img.save(DIST / "ch09-bilibili-cover.png")
    cover = Image.new("RGB", (1200, 900), PAPER)
    cover.paste(img.resize((1200, 675), Image.Resampling.LANCZOS), (0, 112))
    cover.save(DIST / "ch09-bilibili-cover-4x3.png")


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


KEYWORDS = re.compile(r"kicad-cli|DRC|ERC|JSON|Gerber|BOM|J1|CC|0\.\d+ 毫米|三道门|排除|故意违规")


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
