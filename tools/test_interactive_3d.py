#!/usr/bin/env python3
"""Regression coverage for the Chapter 12 first-power-up 3D demo."""
import re
import sys
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HTML = ROOT / "docs" / "interactive" / "ch12-first-power-up-3d.html"
TWO_D_HTML = ROOT / "docs" / "interactive" / "ch12-first-power-up.html"
THREE_PATTERN = re.compile(r"three\.module\.js")

RAILS = ("vbus", "plus5", "plus3v3")
EMPTY_READINGS = {"vbus": None, "plus5": None, "plus3v3": None}


def open_page(browser, html: Path, block_three: bool = False):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    if block_three:
        page.route(THREE_PATTERN, lambda route: route.abort())
    page.goto(html.resolve().as_uri())
    return page, errors


def launch(playwright):
    return playwright.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader"])


def require_api(page) -> None:
    try:
        page.wait_for_function(
            "() => Boolean(window.__powerup3d && window.__powerup3d.selfCheck)",
            timeout=8000,
        )
    except PlaywrightTimeoutError:
        raise AssertionError(
            "3D demo API is missing: window.__powerup3d.selfCheck is not available"
        ) from None


def snapshot(page) -> dict:
    return page.evaluate("window.__powerup3d.snapshot()")


def assert_no_overflow(page) -> None:
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert overflow <= 1, f"page overflows 390px viewport by {overflow}px"


def test_3d_demo_measures_rails_in_power_up_order(html: Path = DEFAULT_HTML) -> None:
    with sync_playwright() as playwright:
        browser = launch(playwright)
        try:
            page, errors = open_page(browser, html)
            require_api(page)
            page.wait_for_selector('[data-status-state="ready"]', timeout=30000)

            check = page.evaluate("window.__powerup3d.selfCheck()")
            assert check["ok"], check
            assert check["targets"] == 3, check
            assert check["labels"] >= 9, check
            assert check["meshes"] >= 30, check
            assert check["canvas"]["width"] > 0 and check["canvas"]["height"] > 0, check

            first = snapshot(page)
            page.wait_for_timeout(400)
            second = snapshot(page)
            assert second["frames"] > first["frames"], (first["frames"], second["frames"])

            assert second["step"] == 0 and second["stepId"] == "short", second
            assert second["powered"] is False, second
            assert second["measurements"] == EMPTY_READINGS, second
            for rail in RAILS:
                target = page.locator(f'[data-target="{rail}"]')
                assert target.count() == 1, f"measurement target {rail} is missing"
                assert target.is_visible(), f"measurement target {rail} is not visible"
            assert page.locator("#readout [data-value]").all_inner_texts() == ["—", "—", "—"]

            def advance(answer: str) -> None:
                page.click("#passButton" if answer == "pass" else "#failButton")
                assert page.locator("#nextButton").is_enabled(), page.locator("#feedback").inner_text()
                page.click("#nextButton")

            advance("pass")
            assert snapshot(page)["step"] == 1
            advance("pass")

            powered = snapshot(page)
            assert powered["step"] == 2, powered
            assert powered["powered"] is True, powered
            assert powered["blocked"] is None, powered
            assert powered["flow"] == {"supply": True}, powered
            assert powered["measurements"] == {"vbus": 5.02, "plus5": None, "plus3v3": None}, powered
            assert page.locator('[data-rail="vbus"] [data-value]').inner_text() == "5.02 V"
            assert page.locator('[data-rail="plus5"] [data-value]').inner_text() == "—"
            assert page.locator('[data-rail="plus3v3"] [data-value]').inner_text() == "—"

            advance("pass")
            second_rail = snapshot(page)
            assert second_rail["step"] == 3, second_rail
            assert second_rail["measurements"] == {"vbus": 5.02, "plus5": 4.97, "plus3v3": None}, second_rail
            assert page.locator('[data-rail="plus5"] [data-value]').inner_text() == "4.97 V"

            advance("pass")
            third_rail = snapshot(page)
            assert third_rail["step"] == 4, third_rail
            assert third_rail["measurements"] == {"vbus": 5.02, "plus5": 4.97, "plus3v3": 3.31}, third_rail
            assert third_rail["flow"] == {"supply": True}, third_rail
            assert page.locator('[data-rail="plus3v3"] [data-value]').inner_text() == "3.31 V"
            assert page.locator('[data-rail="plus3v3"] [data-verdict]').inner_text() == "合格"

            advance("pass")
            finished = snapshot(page)
            assert finished["complete"] is True, finished
            assert finished["status"]["code"] == "complete", finished
            assert finished["powered"] is True, finished

            page.click("#resetView")
            base = snapshot(page)["view"]
            page.locator("#board3d").scroll_into_view_if_needed()
            box = page.locator("#board3d").bounding_box()
            assert box is not None, "3D canvas has no layout box"
            center_x = box["x"] + box["width"] / 2
            center_y = box["y"] + box["height"] / 2
            page.mouse.move(center_x, center_y)
            page.mouse.down()
            page.mouse.move(center_x + 70, center_y + 24, steps=6)
            page.mouse.up()
            rotated = snapshot(page)["view"]
            assert abs(rotated["theta"] - base["theta"]) > 0.05, (base, rotated)

            page.click("#resetView")
            restored = snapshot(page)["view"]
            assert abs(restored["theta"] - base["theta"]) < 1e-6, (base, restored)

            page.mouse.move(center_x, center_y)
            page.mouse.wheel(0, -240)
            zoomed = snapshot(page)["view"]
            assert zoomed["radius"] < restored["radius"] - 5, (restored, zoomed)

            page.click("#resetView")
            page.click("#toggleRotate")
            assert snapshot(page)["view"]["autoRotate"] is True
            assert page.get_attribute("#toggleRotate", "aria-pressed") == "true"
            page.click("#toggleRotate")
            assert snapshot(page)["view"]["autoRotate"] is False

            page.select_option("#scenarioSelect", "short3v3")
            switched = snapshot(page)
            assert switched["step"] == 0 and switched["powered"] is False, switched
            assert switched["scenario"] == "short3v3", switched

            assert_no_overflow(page)
            assert not errors, errors
        finally:
            browser.close()


def test_3d_demo_blocks_power_on_shorted_rail(html: Path = DEFAULT_HTML) -> None:
    with sync_playwright() as playwright:
        browser = launch(playwright)
        try:
            page, errors = open_page(browser, html)
            require_api(page)
            page.wait_for_selector('[data-status-state="ready"]', timeout=30000)

            assert page.evaluate("window.__powerup3d.setScenario('short3v3')") is True
            initial = snapshot(page)
            assert initial["step"] == 0, initial
            assert initial["powered"] is False, initial
            assert initial["shortOhm"] == 0.4, initial
            assert "0.4" in page.locator("#stepProbe").inner_text()
            assert page.locator('[data-target="plus3v3"]').is_visible()

            page.click("#failButton")
            assert page.locator("#nextButton").is_enabled()
            page.click("#nextButton")

            page.click("#passButton")
            page.click("#nextButton")

            blocked = snapshot(page)
            assert blocked["step"] == 2, blocked
            assert blocked["powered"] is False, blocked
            assert blocked["blocked"] == "short", blocked
            assert blocked["measurements"] == EMPTY_READINGS, blocked
            assert blocked["flow"] == {"supply": False}, blocked
            assert blocked["status"]["code"] == "short-blocked", blocked
            assert "短路" in blocked["status"]["text"], blocked
            assert page.locator("#nextButton").is_disabled()
            assert page.locator('[data-rail="vbus"] [data-verdict]').inner_text() == "未上电"

            assert_no_overflow(page)
            assert not errors, errors
        finally:
            browser.close()


def test_3d_view_supports_keyboard_orbit_and_zoom(html: Path = DEFAULT_HTML) -> None:
    with sync_playwright() as playwright:
        browser = launch(playwright)
        try:
            page, errors = open_page(browser, html)
            require_api(page)
            page.wait_for_selector('[data-status-state="ready"]', timeout=30000)

            canvas = page.locator("#board3d")
            assert canvas.get_attribute("role") == "application"
            assert canvas.get_attribute("tabindex") == "0"
            assert canvas.get_attribute("aria-describedby") == "viewHint"
            hint = page.locator("#viewHint").inner_text()
            assert "方向键" in hint and "0" in hint, hint

            canvas.scroll_into_view_if_needed()
            canvas.focus()
            assert page.evaluate("document.activeElement.id") == "board3d"

            start = snapshot(page)["view"]
            page.keyboard.press("ArrowRight")
            turned = snapshot(page)["view"]
            assert turned["theta"] != start["theta"], (start, turned)

            page.keyboard.press("ArrowUp")
            tilted = snapshot(page)["view"]
            assert tilted["phi"] < turned["phi"], (turned, tilted)
            assert 0.16 <= tilted["phi"] <= 1.42, tilted

            scroll_before = page.evaluate("window.scrollY")
            page.keyboard.press("ArrowDown")
            assert page.evaluate("window.scrollY") == scroll_before, "arrow key scrolled the page"

            radius_before = snapshot(page)["view"]["radius"]
            page.keyboard.press("Shift+=")
            radius_after = snapshot(page)["view"]["radius"]
            assert radius_after < radius_before, (radius_before, radius_after)

            page.keyboard.press("0")
            reset = snapshot(page)["view"]
            assert abs(reset["radius"] - start["radius"]) < 0.01, (start, reset)
            assert abs(reset["theta"] - 0.62) < 0.001, reset
            assert abs(reset["phi"] - 0.98) < 0.001, reset

            assert_no_overflow(page)
            assert not errors, errors
        finally:
            browser.close()


def test_3d_demo_offers_offline_fallback_when_three_fails(html: Path = DEFAULT_HTML) -> None:
    with sync_playwright() as playwright:
        browser = launch(playwright)
        try:
            page, errors = open_page(browser, html, block_three=True)
            require_api(page)
            page.wait_for_selector('[data-status-state="error"]', timeout=15000)

            link = page.locator("#fallbackLink")
            assert link.is_visible(), "offline fallback link is not visible"
            href = link.get_attribute("href")
            assert href is not None and href.endswith("ch12-first-power-up.html"), href

            check = page.evaluate("window.__powerup3d.selfCheck()")
            assert check["ok"] is False, check
            assert check["reason"] == "three-load-failed", check
            assert page.locator("#board3d").get_attribute("tabindex") == "-1"

            assert_no_overflow(page)
            assert not errors, errors
        finally:
            browser.close()


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_HTML
    test_3d_demo_measures_rails_in_power_up_order(target)
    test_3d_demo_blocks_power_on_shorted_rail(target)
    test_3d_view_supports_keyboard_orbit_and_zoom(target)
    test_3d_demo_offers_offline_fallback_when_three_fails(target)
    print(f"PASS 3D demo regression: {target}")
