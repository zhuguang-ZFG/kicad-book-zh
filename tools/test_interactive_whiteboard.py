#!/usr/bin/env python3
"""Regression coverage for the Chapter 12 narrative whiteboard mode."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HTML = ROOT / "docs" / "interactive" / "ch12-first-power-up.html"


def test_whiteboard_reveals_power_chain_in_step_order(html: Path = DEFAULT_HTML) -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(html.resolve().as_uri())
            self_check = page.evaluate("window.__powerup.selfCheck()")
            assert self_check["ok"], self_check

            toggle = page.locator("#whiteboardToggle")
            assert toggle.count() == 1, "whiteboard toggle is missing"
            toggle.click()
            assert toggle.get_attribute("aria-pressed") == "true"
            assert page.locator("#bench").get_attribute("data-whiteboard") == "true"
            assert page.locator('[data-node="usb"]').is_visible()
            assert page.locator('[data-node="fuse"]').is_visible()
            assert not page.locator('[data-node="ldo"]').is_visible()
            assert page.locator('[data-tp="vbus"]').is_visible()
            assert page.locator('[data-tp="plus5"]').is_visible()
            assert page.locator('[data-tp="plus3v3"]').is_visible()
            assert page.locator("#bench").get_attribute("data-probe") == "none"

            for _ in range(2):
                page.locator('[data-predict="pass"]').click()
                page.locator("#verifyButton").click()
                page.locator("#nextButton").click()

            assert page.evaluate("window.__powerup.snapshot().step") == 2
            assert page.locator('[data-node="ldo"]').is_visible()
            assert page.locator('[data-tp="vbus"]').is_visible()
            assert page.locator('[data-tp="plus5"]').is_visible()
            assert page.locator('[data-tp="plus3v3"]').is_visible()
            assert page.locator("#bench").get_attribute("data-probe") == "vbus"

            page.locator("#prevButton").click()
            page.locator("#prevButton").click()
            assert page.evaluate("window.__powerup.snapshot().step") == 0
            assert not page.locator('[data-node="ldo"]').is_visible()
            assert page.locator('[data-tp="vbus"]').is_visible()
            assert page.locator('[data-tp="plus5"]').is_visible()
            assert page.locator('[data-tp="plus3v3"]').is_visible()

            page.emulate_media(reduced_motion="reduce")
            duration = page.locator('[data-node="usb"]').evaluate(
                "element => parseFloat(getComputedStyle(element).animationDuration)"
            )
            assert duration < 0.01, duration
            widths = page.evaluate(
                "() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]"
            )
            assert widths[0] == widths[1], widths
            assert not errors, errors
        finally:
            browser.close()


if __name__ == "__main__":
    html = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_HTML
    test_whiteboard_reveals_power_chain_in_step_order(html)
    print(f"Chapter 12 whiteboard regression: OK ({html.name})")
