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
DEFAULT_SCENES = ROOT / ".tmp" / "wb-skill" / "art" / "whiteboard-scenes"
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


def build_ass(srt: Path, out: Path) -> None:
    cues = parse_srt(srt)
    if len(cues) != 12:
        raise SystemExit(f"expected 12 cues, found {len(cues)}")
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
        lines.append(
            f"Dialogue: 0,{ass_time(cue['start'])},{ass_time(cue['end'])},Cap,,0,0,0,,"
            f"{{\\fad(100,0)\\an5\\pos(960,1028)}}{text}"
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
            f"ass='{ass_filter}':fontsdir='C\\:/Windows/Fonts',format=yuv420p[v];"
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
