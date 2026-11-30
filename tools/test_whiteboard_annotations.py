#!/usr/bin/env python3
"""Regression checks for the chapter 12 SRT whiteboard annotations."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WB = HERE / "whiteboard"


def main() -> int:
    scenes = json.loads((WB / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    annotations = sorted((WB / "annotations").glob("*.annotation.json"))
    assert len(annotations) == len(scenes), (len(annotations), len(scenes))

    srt_text = " ".join((WB / "ch12.srt").read_text(encoding="utf-8").split())
    for path, scene in zip(annotations, scenes):
        ann = json.loads(path.read_text(encoding="utf-8"))
        assert ann["canvas"] == {"width": 1672, "height": 941}, path.name
        assert ann["sceneDurationMs"] == scene["sceneDurationMs"], path.name
        previous_end = 0
        for expected, element in enumerate(ann["elements"], 1):
            assert element["sequence"] == expected, (path.name, element["id"])
            region = element["region"]
            x, y, w, h = (region[k] for k in ("x", "y", "width", "height"))
            assert all(isinstance(v, int) for v in (x, y, w, h)), path.name
            assert 0 <= x and 0 <= y and x + w <= 1672 and y + h <= 941, (path.name, element["id"])
            reveal = element["reveal"]
            assert reveal["startMs"] >= previous_end, (path.name, element["id"])
            previous_end = reveal["startMs"] + reveal["durationMs"]
            assert " ".join(element["subtitle"].split()) in srt_text, (path.name, element["id"])
        assert previous_end <= ann["sceneDurationMs"] - 500, path.name

    png = (WB / "art" / "ch12-diagram.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")) == (1672, 941)
    assert "<text" not in (WB / "art" / "ch12-diagram.svg").read_text(encoding="utf-8")
    hand = (WB / "art" / "drawing-hand.png").read_bytes()
    assert hand[:8] == b"\x89PNG\r\n\x1a\n"
    assert (int.from_bytes(hand[16:20], "big"), int.from_bytes(hand[20:24], "big")) == (1069, 1472)
    assert (WB / "art" / "THIRD_PARTY_NOTICES.md").is_file()
    print("WHITEBOARD ANNOTATIONS OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
