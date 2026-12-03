#!/usr/bin/env python3
"""Assemble the narrated, subtitled whiteboard cut from the three scene clips.

The silent scene renderer concatenates only scene durations. This step restores
the SRT's global scene starts with paper holds, burns the captions into the
bottom band, and muxes the narration at -16 LUFS.

Usage:
  python tools/whiteboard/assemble.py --check
  python tools/whiteboard/assemble.py --render \
      --audio .tmp/bili/narration.wav \
      --out yuyu-book/dist/ch12-whiteboard-narrated.mp4
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DEFAULT_SCENES = ROOT / "yuyu-book" / "dist" / "whiteboard-scenes"  # build.py default --out parent
DEFAULT_AUDIO = ROOT / ".tmp" / "bili" / "narration.wav"
DEFAULT_OUT = ROOT / "yuyu-book" / "dist" / "ch12-whiteboard-narrated.mp4"
PAPER = "0xF5EBD7"

_TIME = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})")


def probe_duration(path: Path) -> float:
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    )
    return float(raw.decode().strip())


def scene_files(scenes_dir: Path) -> list[Path]:
    files = sorted(scenes_dir.glob("ch12-scene-*.annotation.mp4"))
    if len(files) != 3:
        raise SystemExit(f"expected 3 scene clips in {scenes_dir}, found {len(files)}")
    return files


def timeline(scenes: list[dict], durations: list[float], audio_duration: float) -> dict:
    pre = scenes[0]["startMs"] / 1000
    pads = []
    for i in range(1, len(scenes)):
        prev_end = scenes[i - 1]["startMs"] / 1000 + durations[i - 1]
        pads.append(round(scenes[i]["startMs"] / 1000 - prev_end, 6))
    tail = round(audio_duration - (scenes[-1]["startMs"] / 1000 + durations[-1]), 6)
    if min([pre, *pads, tail]) < 0:
        raise SystemExit(f"negative paper hold: pre={pre} pads={pads} tail={tail}")
    total = pre + sum(durations) + sum(pads) + tail
    return {"pre": round(pre, 6), "pads": pads, "tail": tail, "total": round(total, 6)}


def parse_srt(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8").lstrip("\ufeff").replace("\r\n", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [line for line in block.split("\n") if line.strip()]
        time_line = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_line is None:
            continue
        times = _TIME.findall(lines[time_line])
        if len(times) < 2:
            continue
        start = sum(int(v) * f for v, f in zip(times[0], (3600, 60, 1, 0.001)))
        end = sum(int(v) * f for v, f in zip(times[1], (3600, 60, 1, 0.001)))
        cues.append({"start": start, "end": end, "text": " ".join(lines[time_line + 1 :])})
    return cues


def ass_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int(seconds % 3600 // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass(srt: Path, out: Path, offset: float = 0.0) -> None:
    cues = parse_srt(srt)
    if len(cues) != 12:
        raise SystemExit(f"expected 12 cues, found {len(cues)}")
    RED = "2020C8"
    ORANGE = "0953B4"
    GREEN = "327D2E"
    INK = "262626"
    EMPHASIS = {
        1: ((r"别急着插电", ORANGE),),
        2: ((r"短路", RED),),
        3: ((r"电阻档", ORANGE), (r"GND", ORANGE),
            (r"VBUS、\+5V 和 \+3V3", ORANGE)),
        4: ((r"高阻", GREEN), (r"立刻停下", RED)),
        5: ((r"限流", ORANGE), (r"100 毫安", ORANGE)),
        6: ((r"VBUS", ORANGE), (r"4\.75 到 5\.25 伏", GREEN)),
        7: ((r"正常", GREEN), (r"\+5V", ORANGE)),
        8: ((r"掉到零伏", RED), (r"保险丝", ORANGE)),
        9: ((r"\+3V3", ORANGE), (r"3\.14 到 3\.47 伏", GREEN)),
        10: ((r"三路都合格", GREEN), (r"ISP", ORANGE)),
        11: ((r"5\.02", GREEN), (r"4\.97", GREEN), (r"3\.31", GREEN)),
        12: ((r"短路", RED), (r"限流", ORANGE),
             (r"VBUS、\+5V、\+3V3", ORANGE)),
    }

    def highlight(text: str, spans: tuple[tuple[str, str], ...]) -> str:
        """Colour only the cue's key terms; the Cap style is already bold."""
        found: list[tuple[int, int, str]] = []
        for pattern, color in spans:
            for match in re.finditer(pattern, text):
                if any(not (match.end() <= s or match.start() >= e) for s, e, _ in found):
                    continue
                found.append((match.start(), match.end(), color))
        found.sort()
        out: list[str] = []
        pos = 0
        for start, end, color in found:
            out.append(text[pos:start])
            out.append(f"{{\\c&H{color}&}}{text[start:end]}{{\\c&H{INK}&}}")
            pos = end
        out.append(text[pos:])
        return "".join(out)

    breaks = {
        3: ("万用表切到电阻档，黑表笔固定在 GND，", "红表笔依次点 VBUS、+5V 和 +3V3。"),
        12: ("记住顺序：先查短路，再限流，", "最后按 VBUS、+5V、+3V3 逐级确认。"),
    }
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
    for i, cue in enumerate(cues, 1):
        text = cue["text"]
        if i in breaks:
            a, b = breaks[i]
            if not (text.startswith(a) and text.endswith(b)):
                raise SystemExit(f"SRT cue {i} no longer matches the expected caption split")
            text = a + "\\N" + b
        text = highlight(text, EMPHASIS.get(i, ()))
        lines.append(
            f"Dialogue: 0,{ass_time(cue['start'] + offset)},{ass_time(cue['end'] + offset)},Cap,,0,0,0,,"
            f"{{\\fad(100,0)\\an5\\pos(960,1028)}}{text}"
        )
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_overlay_ass(out: Path) -> None:
    """Designators, step rail, current flow and formula cards, body-relative."""
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Tag,Microsoft YaHei,24,&H001D2826,&H001D2826,&H00FFFDF7,&H00000000,-1,0,0,0,100,100,0,0,3,9,0,7,0,0,0,1
Style: Card,Microsoft YaHei,28,&H001D2826,&H001D2826,&H00FFFDF7,&H00000000,-1,0,0,0,100,100,0,0,3,18,0,7,0,0,0,1
Style: Plain,Microsoft YaHei,24,&H001D2826,&H001D2826,&H00FFFDF7,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Rail,Microsoft YaHei,22,&H00526268,&H00526268,&H00FFFDF7,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: RailActive,Microsoft YaHei,24,&H000953B4,&H000953B4,&H00FFFDF7,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: RailDot,Microsoft YaHei,18,&H00526268,&H00526268,&H00FFFDF7,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: RailCheck,Microsoft YaHei,22,&H00327D2E,&H00327D2E,&H00FFFDF7,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""
    events = []
    ORANGE = "000953B4"
    GREEN = "00327D2E"
    RED = "002020C8"
    BLUE = "00B45309"
    MUTED = "00526268"
    BORDER = "009FB9C8"
    PAPER = "00D7EBF5"
    INK = "001D2826"
    ref = f"{{\\c&H{ORANGE}&}}"
    ink = f"{{\\c&H{INK}&}}"

    def add(start: float, end: float, style: str, text: str) -> None:
        events.append((start, end, style, text))

    def plain(
        start: float,
        end: float,
        text: str,
        x: int,
        y: int,
        style: str = "Plain",
        fade: tuple[int, int] = (150, 150),
    ) -> None:
        add(start, end, style, f"{{\\an7\\pos({x},{y})\\fad({fade[0]},{fade[1]})}}{text}")

    def tag(start: float, end: float, text: str, x: int, y: int) -> None:
        add(
            start,
            end,
            "Tag",
            f"{{\\an7\\pos({x},{y})\\fad(100,100)\\fscx92\\fscy92"
            f"\\t(0,120,\\fscx102\\fscy102)\\t(120,200,\\fscx100\\fscy100)}}{text}",
        )


    def panel(start: float, end: float, text: str, y: int) -> None:
        add(
            start,
            end,
            "Card",
            f"{{\\an7\\move(1560,{y},1530,{y},0,220)\\fad(120,150)"
            f"\\fscx88\\fscy88\\t(0,180,\\fscx103\\fscy103)"
            f"\\t(180,280,\\fscx100\\fscy100)}}{text}",
        )


    def rect(
        start: float,
        end: float,
        x: int,
        y: int,
        w: int,
        h: int,
        color: str,
        alpha: int | None = None,
        fade: tuple[int, int] = (0, 0),
        grow: str | None = None,
    ) -> None:
        a = f"\\alpha&H{alpha:02X}&" if alpha is not None else ""
        f = f"\\fad({fade[0]},{fade[1]})" if fade != (0, 0) else ""
        g = ""
        if grow == "x":
            g = "\\fscx10\\t(0,180,\\fscx100)"
        elif grow == "y":
            g = "\\fscy10\\t(0,180,\\fscy100)"
        add(
            start,
            end,
            "Plain",
            f"{{\\an7\\p1\\c&H{color}&{a}{f}{g}\\pos({x},{y})}}"
            f"m 0 0 l {w} 0 {w} {h} 0 {h}{{\\p0}}",
        )


    def flow(start: float, x1: int, x2: int, y: int, dur_ms: int = 2400) -> None:
        """A short comet dash on the rail, so it cannot read as a test point."""
        for i in range(3):
            begin = start + i * 0.55
            finish = begin + dur_ms / 1000 + 0.2
            for offset, width, height, alpha in (
                (0, 56, 7, "88"),
                (20, 34, 4, "50"),
                (42, 14, 4, ""),
            ):
                a = f"\\alpha&H{alpha}&" if alpha else ""
                move = (
                    f"\\move({x1 + offset},{y},{x2 + offset},{y},0,{dur_ms})"
                )
                add(
                    begin,
                    finish,
                    "Plain",
                    f"{{\\an7\\p1\\c&H{ORANGE}&{a}\\fad(120,120){move}}}"
                    f"m 0 0 l {width} 0 {width} {height} 0 {height}{{\\p0}}",
                )

    def sweep(start: float, y: int, h: int) -> None:
        """A short light pass across a card at its entrance."""
        add(
            start,
            start + 0.44,
            "Plain",
            f"{{\\an7\\p1\\c&HFFFDF7&\\alpha&HCC&\\fad(60,60)"
            f"\\move(1530,{y},1840,{y},0,380)}}"
            f"m 0 0 l 18 0 18 {h} 0 {h}{{\\p0}}",
        )

    # Left rail: a five-step procedure that stays in sync with the narration.
    rows = [(168, "查短路"), (228, "设限流"), (288, "测 VBUS"), (348, "测 +5V"), (408, "测 +3V3")]
    steps = [
        (4.184, 24.714),
        (25.464, 29.904),
        (30.804, 36.936),
        (36.936, 48.150),
        (48.150, 58.610),
    ]
    rect(1.2, 75.5, 126, 152, 2, 292, BORDER, 0x40)
    plain(1.2, 75.5, f"{{\\fs21\\c&H{ORANGE}&}}五步上电", 112, 112, fade=(200, 200))
    rect(1.2, 75.5, 112, 142, 188, 2, ORANGE, 0x80)
    for (y, label), (active_from, active_to) in zip(rows, steps):
        # Keep the pending row strictly before the active row: overlapping
        # 22 px and 24 px copies read as a doubled label.
        plain(1.2, active_from, label, 148, y, style="Rail", fade=(200, 100))
        plain(1.2, active_from, "●", 118, y - 1, style="RailDot", fade=(200, 100))
        rect(active_from, active_to, 110, y - 6, 190, 36, ORANGE, 0xE8, (120, 80), "x")
        rect(active_from, active_to, 106, y - 6, 4, 36, ORANGE, None, (120, 80), "y")
        plain(active_from, active_to, label, 148, y, style="RailActive", fade=(120, 80))
        plain(
            active_from,
            active_to,
            f"{{\\c&H{ORANGE}&}}●",
            118,
            y - 1,
            style="RailDot",
            fade=(120, 80),
        )
        rect(active_to, 75.5, 114, y - 2, 22, 26, PAPER)
        plain(active_to, 75.5, "✓", 114, y, style="RailCheck", fade=(80, 200))
        plain(active_to, 75.5, f"{{\\c&H00585048&}}{label}", 148, y, style="Rail", fade=(80, 200))
    plain(58.8, 75.5, f"{{\\fs24\\c&H{GREEN}&}}✓ 五步完成", 112, 456, style="RailCheck", fade=(150, 200))
    rect(58.8, 75.5, 112, 446, 188, 2, GREEN, 0x80, (150, 200))
    plain(
        58.8,
        75.5,
        f"{{\\fs19\\c&H{MUTED}&}}下一步：ISP 读签名",
        112,
        492,
        style="Rail",
        fade=(150, 200),
    )

    # Test-point callouts sit in the gaps between component boxes.
    def tp(start: float, end: float, name: str, x: int, dot_x: int, color: str) -> None:
        rect(start, end, dot_x - 1, 212, 2, 16, color, 0x40, (100, 100))
        plain(start, end, f"{{\\fs19\\c&H{color}&}}{name}", x, 230, fade=(100, 150))

    tp(6.8, 29.3, "TP1", 612, 629, RED)
    tp(10.8, 29.3, "TP2", 891, 909, ORANGE)
    tp(14.8, 29.3, "TP3", 1190, 1208, BLUE)
    # Scene 2 draws each rail later than scene 1: vbus 36.5, +5V 40.7,
    # +3V3 45.4 (body time), so the callouts follow the completed dots.
    tp(38.7, 58.6, "TP1", 612, 629, RED)
    tp(42.9, 58.6, "TP2", 891, 909, ORANGE)
    tp(48.1, 58.6, "TP3", 1190, 1208, BLUE)
    tp(69.2, 75.5, "TP1", 612, 629, RED)
    tp(69.2, 75.5, "TP2", 891, 909, ORANGE)
    tp(69.2, 75.5, "TP3", 1190, 1208, BLUE)

    # Scene 1: designators appear as the continuity check is set up.
    tag(2.8, 29.3, f"{ref}J1{ink} USB-C", 320, 323)
    tag(6.6, 29.3, f"{ref}F1{ink} 保险丝", 688, 287)
    tag(10.6, 29.3, f"{ref}LDO{ink} 稳压器", 940, 334)
    tag(14.6, 29.3, f"{ref}ATtiny85{ink}", 1256, 348)
    tag(16.7, 29.3, f"{ref}GND{ink} 回路", 1100, 575)
    # Short-circuit criterion while the meter probes each rail.
    o22 = f"{{\\fs22\\c&H{ORANGE}&}}"
    i27 = f"{{\\fs27\\c&H{INK}&}}"
    g30 = f"{{\\fs30\\c&H{GREEN}&}}"
    o30 = f"{{\\fs30\\c&H{ORANGE}&}}"
    danger = f"{{\\c&H{RED}&}}"
    panel(
        20.0,
        29.3,
        f"{o22}短路判据{i27}\\NR ≈ 0 Ω {danger}⇒ 立刻停下{ink}\\N三路对 GND 都应高阻",
        620,
    )
    rect(20.0, 29.3, 1522, 620, 4, 104, RED, None, (120, 80))
    sweep(20.05, 612, 100)
    legend1 = f"{o22}测点{i27}\\NTP1  VBUS\\NTP2  +5V\\NTP3  +3V3"
    panel(7.0, 29.3, legend1, 790)

    # Scene 2: component designators appear after each element is drawn.
    tag(34.0, 58.6, f"{ref}J1{ink} USB-C", 320, 323)
    tag(38.2, 58.6, f"{ref}F1{ink} 保险丝", 688, 287)
    tag(42.9, 58.6, f"{ref}LDO{ink} 稳压器", 940, 334)
    tag(49.7, 58.6, f"{ref}ATtiny85{ink}", 1256, 348)
    tag(51.8, 58.6, f"{ref}GND{ink} 回路", 1100, 575)
    # Scene 3: same designators after the quick redraw.
    tag(61.2, 75.5, f"{ref}LDO{ink} 稳压器", 940, 334)
    tag(64.3, 75.5, f"{ref}ATtiny85{ink}", 1256, 348)
    tag(67.0, 75.5, f"{ref}J1{ink} USB-C", 320, 323)
    tag(68.0, 75.5, f"{ref}F1{ink} 保险丝", 688, 287)
    tag(69.0, 75.5, f"{ref}GND{ink} 回路", 1100, 575)
    # Formula cards follow cues 6, 8 and 9.
    panel(31.0, 41.2, f"{o22}电压窗口{i27}\\N5 V × (1 ± 5%)\\N{g30}= 4.75 – 5.25 V", 620)
    sweep(31.05, 610, 180)
    panel(
        41.7,
        47.6,
        f"{o22}保险丝判据{i27}\\NV(F1) = VBUS − +5V\\N若 +5V = 0 V\\N{o30}⇒ V(F1) ≈ 5 V",
        620,
    )
    sweep(41.75, 610, 180)
    panel(48.3, 58.6, f"{o22}电压窗口{i27}\\N3.3 V × (1 ± 5%)\\N{g30}= 3.14 – 3.47 V", 620)
    sweep(48.35, 610, 180)
    # Test-point legend stays visible for both measurement scenes.
    legend = (
        f"{o22}测试点{i27}\\NTP1  VBUS   4.75–5.25 V"
        "\\NTP2  +5V     4.75–5.25 V"
        "\\NTP3  +3V3    3.14–3.47 V"
    )
    panel(33.0, 58.6, legend, 790)
    # Scene 3 stacks the readings panel above the legend; shift it clear of
    # the card border (the Card style pads 18 px above its text anchor).
    panel(61.0, 75.5, legend, 810)

    # Measured readings: three rows land in order, then the checks tick on.
    rect(59.8, 73.0, 1516, 604, 312, 178, BORDER, None, (150, 100))
    rect(59.8, 73.0, 1518, 606, 308, 174, PAPER, None, (150, 100))
    rect(59.8, 73.0, 1516, 604, 312, 4, ORANGE, None, (150, 100))
    rect(59.8, 73.0, 1510, 604, 4, 178, GREEN, None, (150, 100))
    sweep(59.85, 598, 186)
    plain(59.8, 73.0, f"{{\\fs22\\c&H{ORANGE}&}}实测读数", 1532, 616, fade=(150, 100))
    for i, (tp_name, rail) in enumerate((("TP1", "VBUS"), ("TP2", "+5V"), ("TP3", "+3V3"))):
        y = 660 + i * 40
        plain(59.8, 73.0, f"{tp_name}  {rail}", 1532, y, fade=(150, 100))
    for i, (value, start) in enumerate((("5.02 V", 60.4), ("4.97 V", 61.0), ("3.31 V", 61.6))):
        y = 660 + i * 40
        plain(59.8, start, f"{{\\c&H{MUTED}&}}—", 1698, y, fade=(150, 80))
        add(
            start,
            73.0,
            "Plain",
            f"{{\\an7\\move(1712,{y},1698,{y},0,180)\\fad(80,100)"
            f"\\fscx80\\fscy80\\t(0,180,\\fscx100\\fscy100)"
            f"\\fs26\\c&H{ORANGE}&}}{value}",
        )
        add(
            start + 0.2,
            73.0,
            "Plain",
            f"{{\\an7\\pos(1800,{y})\\fad(80,100)\\fs24\\c&H{GREEN}&}}✓",
        )

    # Current flow: three pulses per scene, clear of the hand and labels.
    flow(23.0, 440, 1320, 204)
    flow(54.3, 440, 1320, 204)  # after the GND return is drawn
    flow(71.5, 440, 1320, 204)

    # Paper flash hides the two hard scene cuts without a long full-screen wipe.
    for cut in (29.90, 59.56):
        rect(cut, cut + 0.22, 0, 0, 1920, 1080, PAPER, 0x70, (0, 220))

    lines = [header]
    for start, end, style, text in events:
        lines.append(
            f"Dialogue: 1,{ass_time(start)},{ass_time(end)},{style},,0,0,0,,{text}"
        )
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")



def check(args: argparse.Namespace) -> dict:
    scenes = json.loads((HERE / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    clip_durations = [probe_duration(p) for p in scene_files(args.scenes)]
    audio_duration = probe_duration(args.audio)
    plan = timeline(scenes, clip_durations, audio_duration)
    if abs(plan["total"] - audio_duration) > 0.02:
        raise SystemExit(f"timeline {plan['total']} != audio {audio_duration}")
    print(
        f"pre={plan['pre']:.3f}s pads={[round(p, 3) for p in plan['pads']]} "
        f"tail={plan['tail']:.3f}s total={plan['total']:.3f}s"
    )
    print("WHITEBOARD TIMELINE OK")
    return plan


def render(args: argparse.Namespace) -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("ffmpeg and ffprobe are required")
    scenes = json.loads((HERE / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    clips = scene_files(args.scenes)
    durations = [probe_duration(p) for p in clips]
    audio_duration = probe_duration(args.audio)
    plan = timeline(scenes, durations, audio_duration)
    with tempfile.TemporaryDirectory() as td:
        ass = Path(td) / "whiteboard.ass"
        build_ass(HERE / "ch12.srt", ass)
        ass_filter = str(ass).replace("\\", "/").replace(":", "\\:")
        overlay = Path(td) / "overlay.ass"
        build_overlay_ass(overlay)
        overlay_filter = str(overlay).replace("\\", "/").replace(":", "\\:")
        inputs = []
        for clip in clips:
            inputs += ["-i", str(clip)]
        inputs += ["-i", str(args.audio)]
        pad_colors = [
            f"color=c={PAPER}:s=1920x1080:r=30:d={plan['pre']}[p0]",
            f"color=c={PAPER}:s=1920x1080:r=30:d={plan['pads'][0]}[p1]",
            f"color=c={PAPER}:s=1920x1080:r=30:d={plan['pads'][1]}[p2]",
        ]
        video = (
            f"[0:v]trim=duration={durations[0]},setpts=PTS-STARTPTS[s1];"
            f"[1:v]trim=duration={durations[1]},setpts=PTS-STARTPTS[s2];"
            f"[2:v]trim=duration={durations[2]},tpad=stop_mode=clone:stop_duration={plan['tail']},"
            f"setpts=PTS-STARTPTS[s3];"
            + ";".join(pad_colors)
            + ";[p0][s1][p1][s2][p2][s3]concat=n=6:v=1:a=0,fps=30,"
            "scale=1728:972:flags=lanczos,pad=1920:1080:96:0:color=0xF5EBD7,"
            "drawbox=x=0:y=972:w=1920:h=108:color=0xF5EBD7@0.96:t=fill,"
            "drawbox=x=0:y=972:w=1920:h=2:color=0xC8B99F@0.85:t=fill,"
            f"ass='{ass_filter}':fontsdir='C\\:/Windows/Fonts',"
            f"ass='{overlay_filter}':fontsdir='C\\:/Windows/Fonts',format=yuv420p[v];"
            "[3:a]loudnorm=I=-16:TP=-1.5:LRA=11,volume=2.3dB,aresample=48000[a]"
        )
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", *inputs,
                "-filter_complex", video, "-map", "[v]", "-map", "[a]",
                "-t", f"{audio_duration:.3f}", "-c:v", "libx264", "-profile:v", "high",
                "-level", "4.1", "-preset", "medium", "-crf", "18", "-r", "30",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart",
                "-metadata", "title=首板上电：五步电压检查（白板版）",
                "-metadata", "artist=小电讲电路",
                "-metadata", "comment=KiCad 10 教学书 · 第 12 章 书外白板演示",
                str(args.out),
            ],
            check=True,
        )
    print(f"OUTPUT={args.out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--scenes", type=Path, default=DEFAULT_SCENES)
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    if not args.check and not args.render:
        parser.error("choose --check or --render")
    args.scenes = args.scenes.resolve()
    args.audio = args.audio.resolve()
    args.out = args.out.resolve()
    if args.check:
        check(args)
    if args.render:
        check(args)
        render(args)


if __name__ == "__main__":
    main()
