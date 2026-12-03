#!/usr/bin/env python3
"""Package the whiteboard cut with title/end cards in a single encode.

The silent scene clips are concatenated with paper holds by the same timeline
as ``assemble.py``; a 2.5s title card and a 3.0s end card wrap that main body.
Captions are burned once, with a +2.5s offset so they stay aligned with the
narration after the title. A small chapter HUD is drawn over the body only.
No click indicators or other synthetic probe overlays are added.

Usage:
  python tools/whiteboard/package.py --check
  python tools/whiteboard/package.py --render \
      --out yuyu-book/dist/ch12-whiteboard-final.mp4
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from assemble import (
    HERE,
    PAPER,
    ROOT,
    build_ass,
    build_overlay_ass,
    probe_duration,
    scene_files,
    timeline,
)

DEFAULT_SCENES = ROOT / "yuyu-book" / "dist" / "whiteboard-scenes"  # build.py default --out parent
DEFAULT_AUDIO = ROOT / ".tmp" / "bili" / "narration.wav"
DEFAULT_OUT = ROOT / "yuyu-book" / "dist" / "ch12-whiteboard-final.mp4"
TITLE_S = 2.5
END_S = 3.0
FONT_REGULAR = Path("C:/Windows/Fonts/msyh.ttc")
FONT_BOLD = Path("C:/Windows/Fonts/msyhbd.ttc")
INK = (38, 40, 29)
ORANGE = (180, 83, 9)
GREEN = (46, 125, 50)
MUTED = (104, 98, 82)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REGULAR
    if not path.is_file():
        raise SystemExit(f"missing font: {path}")
    return ImageFont.truetype(str(path), size)


def draw_card(out: Path, kind: str) -> None:
    """Render a 1920x1080 paper card matching the whiteboard palette."""
    paper_rgb = tuple(int(PAPER[i : i + 2], 16) for i in (2, 4, 6))
    img = Image.new("RGB", (1920, 1080), paper_rgb)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1920, 6), fill=ORANGE)
    if kind == "title":
        d.text((120, 248), "KiCad 10 教学书 · 第 12 章", font=font(30), fill=ORANGE)
        d.text((112, 320), "首板上电", font=font(150, True), fill=INK)
        d.text((120, 530), "五步电压检查（白板版）", font=font(64, True), fill=ORANGE)
        d.rectangle((112, 620, 118, 668), fill=ORANGE)
        d.text((132, 618), "上电前少一步，可能直接烧片",
               font=font(40, True), fill=(200, 32, 32))
        d.text((120, 700), "先查短路，再限流，按 VBUS → +5V → +3V3 逐级确认。",
               font=font(34), fill=MUTED)
        d.text((120, 756), "J1 → F1 → LDO → ATtiny85　·　TP1 / TP2 / TP3",
               font=font(30), fill=MUTED)
        d.text((120, 990), "小电讲电路 · 书外白板演示 · 约 81 秒", font=font(26), fill=MUTED)
    elif kind == "end":
        d.text((120, 168), "KiCad 10 教学书 · 第 12 章", font=font(30), fill=ORANGE)
        d.text((112, 232), "三路电压全部合格", font=font(108, True), fill=INK)
        d.text((120, 398), "逐级读数", font=font(34, True), fill=MUTED)
        rows = (
            ("TP1", "VBUS", "5.02 V", "4.75–5.25 V"),
            ("TP2", "+5V", "4.97 V", "4.75–5.25 V"),
            ("TP3", "+3V3", "3.31 V", "3.14–3.47 V"),
        )
        for i, (tp, name, value, limit) in enumerate(rows):
            y = 470 + i * 140
            d.text((140, y + 10), tp, font=font(28, True), fill=ORANGE)
            d.text((220, y), name, font=font(44, True), fill=INK)
            d.text((440, y - 8), value, font=font(64, True), fill=ORANGE)
            d.text((840, y + 14), f"合格范围 {limit}", font=font(28), fill=MUTED)
            d.text((1620, y + 10), "合格", font=font(34, True), fill=GREEN)
        d.text((120, 862), "判据：V = 标称 × (1 ± 5%)", font=font(30), fill=MUTED)
        d.text((120, 918), "下一章 → ISP 读签名与烧录", font=font(34, True), fill=ORANGE)
        d.text((120, 990), "小电讲电路 · 书外白板演示 · 约 81 秒", font=font(26), fill=MUTED)
    else:
        raise SystemExit(f"unknown card kind: {kind}")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)


def check(args: argparse.Namespace) -> dict:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("ffmpeg and ffprobe are required")
    clips = scene_files(args.scenes)
    durations = [probe_duration(p) for p in clips]
    audio_duration = probe_duration(args.audio)
    scenes = json.loads((HERE / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    plan = timeline(scenes, durations, audio_duration)
    packaged = round(TITLE_S + plan["total"] + END_S, 6)
    print(
        f"title={TITLE_S:.3f}s pre={plan['pre']:.3f}s pads={plan['pads']} "
        f"tail={plan['tail']:.3f}s end={END_S:.3f}s total={packaged:.3f}s "
        f"subtitle-offset=+{TITLE_S:.3f}s"
    )
    print("WHITEBOARD PACKAGE OK")
    return {"plan": plan, "durations": durations, "packaged": packaged}


def render(args: argparse.Namespace) -> None:
    info = check(args)
    plan, durations = info["plan"], info["durations"]
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        title, end, ass = temp / "title.png", temp / "end.png", temp / "whiteboard.ass"
        draw_card(title, "title")
        draw_card(end, "end")
        build_ass(HERE / "ch12.srt", ass, offset=TITLE_S)
        ass_filter = str(ass).replace("\\", "/").replace(":", "\\:")
        overlay = temp / "overlay.ass"
        build_overlay_ass(overlay)
        overlay_filter = str(overlay).replace("\\", "/").replace(":", "\\:")
        pads = plan["pads"]
        video = (
            f"[0:v]scale=1920:1080,fade=t=in:st=0:d=0.4:color={PAPER},"
            f"fade=t=out:st=2.1:d=0.4:color={PAPER},trim=duration={TITLE_S},"
            "setpts=PTS-STARTPTS[t];"
            f"color=c={PAPER}:s=1920x1080:r=30:d={plan['pre']}[p0];"
            f"color=c={PAPER}:s=1920x1080:r=30:d={pads[0]}[p1];"
            f"color=c={PAPER}:s=1920x1080:r=30:d={pads[1]}[p2];"
            f"[1:v]trim=duration={durations[0]},setpts=PTS-STARTPTS[s1];"
            f"[2:v]trim=duration={durations[1]},setpts=PTS-STARTPTS[s2];"
            f"[3:v]trim=duration={durations[2]},"
            f"tpad=stop_mode=clone:stop_duration={plan['tail']},setpts=PTS-STARTPTS[s3];"
            "[p0][s1][p1][s2][p2][s3]concat=n=6:v=1:a=0,"
            f"scale=1728:972:flags=lanczos,pad=1920:1080:96:0:color={PAPER},"
            f"drawbox=x=0:y=972:w=1920:h=108:color={PAPER}@0.96:t=fill,"
            "drawbox=x=0:y=972:w=1920:h=2:color=0xC8B99F@0.85:t=fill,"
            "drawbox=x=0:y=0:w=iw:h=3:color=0xB45309@0.60:t=fill,"
            "drawbox=x=120:y=26:w=302:h=48:color=0xF5EBD7@0.88:t=fill,"
            "drawtext=fontfile='C\\:/Windows/Fonts/msyh.ttc':"
            "text='第 12 章 · 白板版':fontcolor=0x26281D:fontsize=26:x=136:y=36[m0];"
            f"[m0]ass='{overlay_filter}':fontsdir='C\\:/Windows/Fonts'[m];"
            f"[5:v]scale=1920:1080,fade=t=in:st=0:d=0.4:color={PAPER},"
            f"trim=duration={END_S},setpts=PTS-STARTPTS[e];"
            "[t][m][e]concat=n=3:v=1:a=0,"
            f"ass='{ass_filter}':fontsdir='C\\:/Windows/Fonts',format=yuv420p[v];"
        )
        nar_audio = (
            f"[4:a]loudnorm=I=-16:TP=-1.5:LRA=11,volume=2.3dB,"
            f"adelay={int(TITLE_S * 1000)}:all=1,"
            f"apad=pad_dur={END_S},atrim=duration={info['packaged']}[nar]"
        )
        if args.music:
            fade_out = max(0.0, info["packaged"] - 4.0)
            audio_filter = nar_audio + (
                f";[6:a]atrim=duration={info['packaged']},asetpts=PTS-STARTPTS,"
                f"volume={args.music_gain}dB,afade=t=in:st=0:d=1.5,"
                f"afade=t=out:st={fade_out:.3f}:d=4[mus];"
                "[nar][mus]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]"
            )
        else:
            audio_filter = nar_audio.replace("[nar]", "[a]")
        video += audio_filter
        inputs = [
            "-loop", "1", "-framerate", "30", "-t", f"{TITLE_S:.3f}", "-i", str(title),
        ]
        for clip in scene_files(args.scenes):
            inputs += ["-i", str(clip)]
        inputs += [
            "-i", str(args.audio),
            "-loop", "1", "-framerate", "30", "-t", f"{END_S:.3f}", "-i", str(end),
        ]
        if args.music:
            inputs += ["-i", str(args.music)]
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", *inputs,
                "-filter_complex", video, "-map", "[v]", "-map", "[a]",
                "-t", f"{info['packaged']:.3f}",
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
                "-preset", "medium", "-crf", str(args.crf), "-r", "30",
                "-c:a", "aac", "-b:a", args.aac, "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart",
                "-metadata", "title=首板上电：五步电压检查（白板版）",
                "-metadata", "artist=小电讲电路",
                "-metadata", "comment=KiCad 10 教学书 · 第 12 章 · 书外白板演示",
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
    parser.add_argument("--crf", type=int, default=18)
    parser.add_argument("--aac", default="192k")
    parser.add_argument("--music", type=Path)
    parser.add_argument("--music-gain", type=float, default=-20.0)
    args = parser.parse_args()
    if not args.check and not args.render:
        parser.error("choose --check or --render")
    args.scenes = args.scenes.resolve()
    args.audio = args.audio.resolve()
    args.out = args.out.resolve()
    if args.music:
        args.music = args.music.resolve()
        if not args.music.is_file():
            parser.error(f"music file not found: {args.music}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.check:
        check(args)
    if args.render:
        render(args)


if __name__ == "__main__":
    main()
