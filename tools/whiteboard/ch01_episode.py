#!/usr/bin/env python3
"""Build the chapter 1 overview episode: 文件—编辑器—制造输出.

The visual language matches the chapter 12 cut: warm paper, orange accents,
burned-in keyword captions, original synthesized BGM, and a 2.5 s title.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tmp" / "ch01"
ART = WORK / "art"
AUDIO = WORK / "audio"
SEG = WORK / "segments"
OUT = ROOT / "yuyu-book" / "dist" / "ch01-whiteboard-final.mp4"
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
    ("c01", "flow", "KiCad 不是一张图，而是一组由不同编辑器维护的工程数据。"),
    ("c02", "flow", "一块板拆开看：原理图、PCB、符号库、封装库，再加一个工程文件。"),
    ("c03", "flow", "工程文件 .kicad_pro 是总目录，保存设置，不保存电路本身。"),
    ("c04", "toolmap", "原理图 .kicad_sch 回答电气上谁连着谁。"),
    ("c05", "toolmap", "PCB 文件 .kicad_pcb 回答封装放哪、铜线怎么走。"),
    ("c06", "toolmap", "符号库 .kicad_sym 定义原理图符号；封装库 .kicad_mod 定义焊盘和丝印。"),
    ("c07", "files", "引脚号和焊盘号必须一一对应，否则连接会落到错误的焊盘。"),
    ("c08", "files", "能描述设计意图的文件进版本库；缓存、备份和本地界面状态不进。"),
    ("c09", "version", "安装稳定版 10.0.x，先用 kicad-cli version 确认版本。"),
    ("c10", "version", "新建 usb_breath_led 工程，保存一次，再进原理图和 PCB 编辑器。"),
    ("c11", "roadmap", "这一章不要求画完电路，先把文件、编辑器和制造输出的地图建立起来。"),
    ("c12", "roadmap", "下一章，从 USB-C 供电入口画出第一张最小原理图。"),
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(BOLD if bold else REG), size)


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def probe(path: Path) -> float:
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    )
    return float(raw.decode().strip())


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


def card(d: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], name: str, role: str, desc: str) -> None:
    x, y, w, h = xy
    d.rounded_rectangle((x, y, x + w, y + h), radius=22, outline=(200, 185, 159), width=3)
    d.text((x + 28, y + 24), name, font=font(34, True), fill=ORANGE)
    d.text((x + 28, y + 78), role, font=font(30, True), fill=INK)
    d.text((x + 28, y + 126), desc, font=font(23), fill=MUTED)


def draw_files() -> Path:
    img, d = draw_base("五类文件，各管一件事", "第 1 章 · 工程数据地图")
    items = [
        (".kicad_pro", "工程总目录", "设置、组织与库表"),
        (".kicad_sch", "原理图", "谁连着谁；符号与网络"),
        (".kicad_pcb", "PCB", "封装、板框、铜与规则"),
        (".kicad_sym", "符号库", "引脚名与电气类型"),
        (".kicad_mod", "封装库", "焊盘、丝印与 courtyard"),
    ]
    for i, (name, role, desc) in enumerate(items):
        x = 120 + (i % 3) * 570
        y = 300 + (i // 3) * 260
        card(d, (x, y, 520, 210), name, role, desc)
    out = ART / "files.png"
    img.save(out)
    return out


def draw_version() -> Path:
    img, d = draw_base("先固定版本，再新建工程", "第 1 章 · 从第一行命令开始")
    d.rounded_rectangle((120, 300, 940, 760), radius=26, fill=INK)
    d.text((170, 340), "$ kicad-cli version", font=font(34, True), fill=ORANGE)
    d.text((170, 410), "10.0.x", font=font(72, True), fill=PAPER)
    d.line((170, 552, 188, 570, 216, 532), fill=(120, 220, 130), width=6)
    d.text((232, 530), "稳定版主线", font=font(36, True), fill=(120, 220, 130))
    d.text((170, 610), "把实际补丁号写进工程 README。", font=font(24), fill=(200, 195, 180))

    d.rounded_rectangle((1040, 300, 1800, 760), radius=26, outline=(200, 185, 159), width=3)
    d.text((1080, 340), "usb_breath_led/", font=font(36, True), fill=INK)
    for i, name in enumerate((
        "usb_breath_led.kicad_pro",
        "usb_breath_led.kicad_sch",
        "usb_breath_led.kicad_pcb",
        "sym-lib-table  ·  fp-lib-table",
    )):
        d.text((1080, 410 + i * 66), name, font=font(25), fill=MUTED if i < 3 else ORANGE)
    out = ART / "version.png"
    img.save(out)
    return out


def draw_roadmap() -> Path:
    img, d = draw_base("从入门到精通的路线", "第 1 章 · 先把地图立起来")
    rows = [
        ("01", "认识 KiCad", "文件、编辑器、制造输出", True),
        ("02–04", "原理图与库", "符号、网络、ERC、封装", False),
        ("05–09", "把图变成板", "布局、布线、铺铜、DRC", False),
        ("10–12", "把板做出来", "制造文件、打样、上电", False),
        ("13–15", "把流程做成系统", "仿真、库规范、自动化", False),
    ]
    for i, (num, title, sub, active) in enumerate(rows):
        y = 300 + i * 120
        color = ORANGE if active else (200, 185, 159)
        d.rounded_rectangle((120, y, 1800, y + 92), radius=18,
                            fill=(250, 242, 228) if active else None,
                            outline=color, width=4 if active else 2)
        d.text((150, y + 18), num, font=font(30, True), fill=ORANGE if active else MUTED)
        d.text((330, y + 12), title, font=font(34, True), fill=INK if active else MUTED)
        d.text((760, y + 20), sub, font=font(24), fill=MUTED)
        if active:
            d.text((1640, y + 22), "当前", font=font(24, True), fill=ORANGE)
    out = ART / "roadmap.png"
    img.save(out)
    return out


def draw_title() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 250), "KiCad 10 · 从入门到精通", font=font(30), fill=ORANGE)
    d.text((110, 330), "第 1 章", font=font(74, True), fill=ORANGE)
    d.text((104, 430), "认识 KiCad", font=font(150, True), fill=INK)
    d.text((120, 630), "从工程数据到制造输出", font=font(56), fill=MUTED)
    d.text((120, 760), "文件 · 编辑器 · 库 · 制造数据", font=font(34), fill=ORANGE)
    d.text((120, 990), "小电讲电路 · 书外白板演示", font=font(26), fill=MUTED)
    out = ART / "title.png"
    img.save(out)
    return out


def draw_end() -> Path:
    img = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    d.text((120, 210), "第 1 章 · 认识 KiCad", font=font(30), fill=ORANGE)
    d.text((108, 300), "先把地图立起来", font=font(96, True), fill=INK)
    d.text((120, 470), "工程文件  ·  原理图  ·  PCB  ·  符号库  ·  封装库", font=font(36), fill=MUTED)
    d.text((120, 650), "下一章：原理图第一笔", font=font(56, True), fill=ORANGE)
    d.text((120, 780), "从 USB-C 供电入口画出第一张最小原理图。", font=font(30), fill=MUTED)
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
        text = cue["text"]
        text = re.sub(r"(\.[a-z_]+)",
                      lambda m: f"{{\\c&H0953B4&}}{m.group(1)}{{\\c&H262626&}}", text)
        text = re.sub(r"(kicad-cli version)",
                      lambda m: f"{{\\c&H0953B4&}}{m.group(1)}{{\\c&H262626&}}", text)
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
        ("flow", ["c01", "c02", "c03"]),
        ("toolmap", ["c04", "c05", "c06"]),
        ("files", ["c07", "c08"]),
        ("version", ["c09", "c10"]),
        ("roadmap", ["c11", "c12"]),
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
                   f"scale=1920:1080,format=yuv420p,fade=t=in:st=0:d=0.25:color=0xF5EBD7",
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
    fade = max(0.0, total - 4.0)
    run([
        "ffmpeg", "-y", "-i", str(narration), "-i", str(bgm),
        "-filter_complex",
        f"[1:a]atrim=duration={total:.3f},volume=-20dB,"
        f"afade=t=in:st=0:d=1.5,afade=t=out:st={fade:.3f}:d=4[mus];"
        f"[0:a][mus]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,volume=1.9dB[a]",
        "-map", "[a]", "-ar", "48000", "-ac", "2", str(out),
    ])
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    ART.mkdir(parents=True, exist_ok=True)
    draw_title()
    draw_files()
    draw_version()
    draw_roadmap()
    draw_end()
    narration, cues = build_audio()
    captions = build_captions(cues)
    ranges = scene_ranges(cues)
    total = ranges[-1][3]
    print("total", round(total, 3), "cues", len(cues))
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
        print("OUTPUT", OUT)


if __name__ == "__main__":
    main()
