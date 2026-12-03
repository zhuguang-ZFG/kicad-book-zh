#!/usr/bin/env python3
"""Timeline checks for the narrated whiteboard assembly."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WB = HERE / "whiteboard"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_assemble():
    return load_module("wb_assemble", WB / "assemble.py")


def test_default_scene_contract() -> None:
    assemble = load_assemble()
    build = load_module("wb_build", WB / "build.py")
    sys.path.insert(0, str(WB))
    package = load_module("wb_package", WB / "package.py")
    expected = (build.DEFAULT_OUT.parent / "whiteboard-scenes").resolve()
    assert assemble.DEFAULT_SCENES.resolve() == expected, (
        f"assemble default {assemble.DEFAULT_SCENES} != build output {expected}"
    )
    assert package.DEFAULT_SCENES.resolve() == expected, (
        f"package default {package.DEFAULT_SCENES} != build output {expected}"
    )


def main() -> int:
    assemble = load_assemble()
    test_default_scene_contract()
    scenes = json.loads((WB / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    plan = assemble.timeline(scenes, [29.1, 27.8, 13.666667], 75.516)
    assert abs(plan["pre"] - 0.8) < 1e-6
    assert abs(plan["pads"][0] - 0.904) < 1e-6
    assert abs(plan["pads"][1] - 0.956) < 1e-6
    assert abs(plan["tail"] - 2.289333) < 1e-6
    assert abs(plan["total"] - 75.516) < 1e-6

    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "subs.ass"
        assemble.build_ass(WB / "ch12.srt", out)
        ass = out.read_text(encoding="utf-8")
        assert ass.count("Dialogue:") == 12
        assert "\\fad(100,0)" in ass
        assert "\\fad(100,100)" not in ass
        assert ass.count("\\N") == 2
    print("WHITEBOARD TIMELINE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
