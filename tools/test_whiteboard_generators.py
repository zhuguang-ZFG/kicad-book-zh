#!/usr/bin/env python3
"""Regression checks for the whiteboard cover and music generators."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
WB = HERE / "whiteboard"
ROOT = HERE.parent


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None:
        raise RuntimeError(f"cannot create import spec for {path}")
    loader = spec.loader
    if loader is None:
        raise RuntimeError(f"no loader for {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    loader.exec_module(module)
    return module


def test_default_paths_are_repo_rooted() -> None:
    for name, filename in (("wb_cover", "cover.py"), ("wb_music", "music.py")):
        module = load_module(name, WB / filename)
        default = module.DEFAULT_OUT
        assert default.is_absolute(), (filename, default)
        assert ROOT in default.parents, (filename, default, ROOT)


def test_music_accepts_short_duration() -> None:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "short.wav"
        subprocess.run(
            [
                sys.executable,
                str(WB / "music.py"),
                "--duration",
                "0.2",
                "--out",
                str(out),
            ],
            check=True,
            timeout=30,
        )
        with wave.open(str(out), "rb") as wav:
            assert wav.getnchannels() == 2
            assert wav.getframerate() == 48000
            assert abs(wav.getnframes() / wav.getframerate() - 0.2) < 1e-6


def main() -> int:
    test_default_paths_are_repo_rooted()
    test_music_accepts_short_duration()
    print("WHITEBOARD GENERATORS OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
