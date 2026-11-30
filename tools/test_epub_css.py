#!/usr/bin/env python3
"""Regression coverage for narrow-screen EPUB stylesheet behavior."""
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSS = ROOT / "yuyu-book" / "epub.css"
LONG_TOKEN = '(pad "1" smd roundrect (at -0.9125 0) (size 1.025 1.4) (layers "F.Cu" "F.Paste" "F.Mask"))'
EPUB_TOKEN = LONG_TOKEN.replace(" ", "\u00a0")
ORNAMENT = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 250 22'%3E%3C/svg%3E"


def test_epub_css_wraps_without_page_overflow(css: Path = DEFAULT_CSS) -> None:
    fixture = """<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" lang="zh-CN"><head><meta charset="utf-8" />
<style>__CSS__</style>
</head><body>
<p><code>__TOKEN__</code></p>
<table><thead><tr><th>项目</th><th>说明</th><th>来源</th></tr></thead>
<tbody><tr><td>EPUB</td><td>窄屏阅读</td><td style="white-space: nowrap">__TOKEN__</td></tr></tbody></table>
<span class="ch-emblem"><img src="__SVG__" alt=""></span>
<img class="hr-knot" src="__SVG__" alt="">
<img class="ch-trace" src="__SVG__" alt="">
<img class="ch-rut" src="__SVG__" alt="">
</body></html>"""
    fixture = fixture.replace("__CSS__", css.read_text(encoding="utf-8"))
    fixture = fixture.replace("__TOKEN__", EPUB_TOKEN).replace("__SVG__", ORNAMENT)
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "fixture.html"
        html.write_text(fixture, encoding="utf-8")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 390, "height": 844})
                page.goto(html.as_uri())
                metrics = page.evaluate(
                    """() => {
                        const code = document.querySelector('p code');
                        const table = document.querySelector('table');
                        const rect = code.getBoundingClientRect();
                        const size = (selector) => {
                            const rect = document.querySelector(selector).getBoundingClientRect();
                            return { width: rect.width, height: rect.height };
                        };
                        return {
                            innerWidth,
                            docScrollWidth: document.documentElement.scrollWidth,
                            clientWidth: document.documentElement.clientWidth,
                            codeWidth: rect.width,
                            codeRight: rect.right,
                            codeText: code.textContent,
                            tableClientWidth: table.clientWidth,
                            tableScrollWidth: table.scrollWidth,
                            emblem: size('.ch-emblem'),
                            knot: size('img.hr-knot'),
                            trace: size('img.ch-trace'),
                            rut: size('img.ch-rut'),
                        };
                    }"""
                )
            finally:
                browser.close()

    assert metrics["docScrollWidth"] == metrics["clientWidth"], metrics
    assert metrics["codeRight"] <= metrics["innerWidth"] + 1, metrics
    assert metrics["codeText"] == EPUB_TOKEN, metrics
    assert metrics["tableScrollWidth"] > metrics["tableClientWidth"], metrics
    assert 40 <= metrics["emblem"]["width"] <= 52, metrics
    assert 45 <= metrics["knot"]["width"] <= 55, metrics
    assert metrics["trace"]["width"] <= 337, metrics
    assert metrics["rut"]["width"] <= 273, metrics
    assert abs(metrics["trace"]["height"] / metrics["trace"]["width"] - 22 / 250) < .01, metrics
    assert abs(metrics["rut"]["height"] / metrics["rut"]["width"] - 22 / 250) < .01, metrics


if __name__ == "__main__":
    css = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_CSS
    test_epub_css_wraps_without_page_overflow(css)
    print(f"EPUB narrow-screen regression: OK ({css.name})")
