#!/usr/bin/env python3
"""Build the chapter 12 SRT whiteboard animation.

The drawing engine is the external MIT-licensed skill
``geeklee/srt-whiteboard-animation``. It is not vendored here; point
``WHITEBOARD_SKILL`` at a clone (or use the default development checkout).

Usage:
  python tools/whiteboard/build.py --check
  python tools/whiteboard/build.py --render [--out yuyu-book/dist/ch12-whiteboard.mp4]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DEFAULT_SKILL = ROOT / ".tmp" / "wb-skill" / "repo"
DEFAULT_OUT = ROOT / "yuyu-book" / "dist" / "ch12-whiteboard.mp4"


def annotation_files() -> list[Path]:
    return sorted((HERE / "annotations").glob("*.annotation.json"))


def load_scenes() -> list[dict]:
    return json.loads((HERE / "scenes.json").read_text(encoding="utf-8"))["scenes"]


def check() -> None:
    scenes = load_scenes()
    files = annotation_files()
    if len(files) != len(scenes):
        raise SystemExit(f"expected {len(scenes)} annotations, found {len(files)}")

    srt = (HERE / "ch12.srt").read_text(encoding="utf-8")
    srt_text = " ".join(srt.replace("\r\n", "\n").split())

    for path, scene in zip(files, scenes):
        ann = json.loads(path.read_text(encoding="utf-8"))
        canvas = ann["canvas"]
        if (canvas["width"], canvas["height"]) != (1672, 941):
            raise SystemExit(f"{path.name}: canvas must be 1672x941")
        if ann["sceneDurationMs"] != scene["sceneDurationMs"]:
            raise SystemExit(f"{path.name}: sceneDurationMs does not match SRT scene")

        previous_end = 0
        for expected, element in enumerate(ann["elements"], 1):
            if element["sequence"] != expected:
                raise SystemExit(f"{path.name}: sequence must be 1..n")
            region = element["region"]
            x, y, w, h = (region[k] for k in ("x", "y", "width", "height"))
            if not all(isinstance(v, int) for v in (x, y, w, h)):
                raise SystemExit(f"{path.name}: region coordinates must be integers")
            if x < 0 or y < 0 or x + w > canvas["width"] or y + h > canvas["height"]:
                raise SystemExit(f"{path.name}: region outside canvas: {element['id']}")
            reveal = element["reveal"]
            start, duration = reveal["startMs"], reveal["durationMs"]
            if start < previous_end:
                raise SystemExit(f"{path.name}: overlapping reveal at {element['id']}")
            previous_end = start + duration
            subtitle = " ".join(element["subtitle"].split())
            if not subtitle or subtitle not in srt_text:
                raise SystemExit(f"{path.name}: subtitle not found in SRT: {element['id']}")

        if previous_end > ann["sceneDurationMs"] - 500:
            raise SystemExit(f"{path.name}: needs at least 500 ms of final hold")

    png = (HERE / "art" / "ch12-diagram.png").read_bytes()
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("art/ch12-diagram.png is not a PNG")
    width, height = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
    if (width, height) != (1672, 941):
        raise SystemExit(f"art/ch12-diagram.png is {width}x{height}, expected 1672x941")
    svg = (HERE / "art" / "ch12-diagram.svg").read_text(encoding="utf-8")
    if "<text" in svg:
        raise SystemExit("art/ch12-diagram.svg must stay text-free")
    print("WHITEBOARD ANNOTATIONS OK")


def render(out: Path) -> None:
    skill = Path(os.environ.get("WHITEBOARD_SKILL", DEFAULT_SKILL)).resolve()
    renderer = skill / "scripts" / "render_stream_whiteboard.py"
    merger = skill / "scripts" / "merge_scenes.py"
    if not renderer.exists() or not merger.exists():
        raise SystemExit(
            "whiteboard skill not found; clone geeklee/srt-whiteboard-animation "
            "and set WHITEBOARD_SKILL to its root"
        )

    venv = skill / (".venv/Scripts/python.exe" if sys.platform.startswith("win") else ".venv/bin/python")
    python = venv if venv.exists() else Path(sys.executable)
    scenes_dir = out.parent / "whiteboard-scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    parts: list[str] = []
    for path in annotation_files():
        part = scenes_dir / f"{path.stem}.mp4"
        subprocess.run(
            [
                str(python), str(renderer), str(HERE / "art" / "ch12-diagram.png"),
                str(path), str(part), str(HERE / "art" / "drawing-hand.png"), "--ink-path", "skeleton", "--cap-long-edge", "1920", "--fps", "30",
            ],
            check=True,
        )
        parts.append(str(part))
    subprocess.run([str(python), str(merger), "--inputs", *parts, "--output", str(out)], check=True)
    print(f"OUTPUT={out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    if not args.check and not args.render:
        parser.error("choose --check or --render")
    if args.check:
        check()
    if args.render:
        check()
        render(args.out.resolve())


if __name__ == "__main__":
    main()
