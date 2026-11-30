#!/usr/bin/env python3
"""Regression coverage for EPUB fragment targets after Div unwrapping."""
import posixpath
import shutil
import sys
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
FILTER = ROOT / "yuyu-book" / "epub.lua"
FIXTURE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>Fixture</title></head><body>
<div class="sheet">
  <nav><ul>
    <li><a href="#kicad-ch01">第 1 章</a></li>
    <li><a href="#kicad-p1">第一篇</a></li>
    <li><a href="#kicad-apxd">术语表</a></li>
  </ul></nav>
  <div class="header chapter-head"><h1>第一章</h1></div>
  <div class="chapter-body"><h2 id="kicad-ch01-section">1.1 小节</h2><p>正文</p></div>
  <div id="kicad-p1" class="part-divider"><h1>第一篇</h1></div>
  <div class="header chapter-head"><h1>术语表</h1></div>
  <div class="chapter-body"><p>术语</p></div>
</div>
</body></html>"""


def test_epub_filter_preserves_internal_targets(filter_path: Path = FILTER) -> None:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise RuntimeError("pandoc is required for the EPUB filter regression")

    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "fixture.html"
        output = Path(tmp) / "fixture.epub"
        source.write_text(FIXTURE, encoding="utf-8")
        subprocess.run(
            [pandoc, str(source), "-o", str(output), "--split-level=1",
             "--lua-filter", str(filter_path)],
            check=True,
            capture_output=True,
            text=True,
        )
        with ZipFile(output) as archive:
            names = set(archive.namelist())
            documents = {
                name: BeautifulSoup(archive.read(name), "xml")
                for name in names
                if name.startswith("EPUB/text/") and name.endswith(".xhtml")
            }
            broken = []
            for source_name, document in documents.items():
                for link in document.select("a[href]"):
                    href = unquote(str(link["href"]))
                    parsed = urlsplit(href)
                    if parsed.scheme or href.startswith("//"):
                        continue
                    target = (
                        posixpath.normpath(posixpath.join(
                            posixpath.dirname(source_name), parsed.path
                        ))
                        if parsed.path else source_name
                    )
                    if target not in names:
                        broken.append((source_name, href, "missing file"))
                    elif parsed.fragment and not documents[target].find(id=parsed.fragment):
                        broken.append((source_name, href, "missing fragment"))
            assert not broken, broken

            defined = {
                str(element["id"])
                for document in documents.values()
                for element in document.select("[id]")
            }
            assert {"kicad-ch01", "kicad-p1", "kicad-apxd"} <= defined, defined


def test_epub_svg_media_preserves_semantics(filter_path: Path = FILTER) -> None:
    book_root = str(ROOT / "yuyu-book")
    if book_root not in sys.path:
        sys.path.insert(0, book_root)
    from yuyu_book import deco
    from yuyu_book.products import tokens

    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise RuntimeError("pandoc is required for the EPUB SVG regression")

    fixture = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>SVG fixture</title></head>
<body><h1>SVG fixture</h1>{deco.trace("fixture")}{tokens.BRUSH}</body></html>"""
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "fixture.html"
        output = Path(tmp) / "fixture.epub"
        source.write_text(fixture, encoding="utf-8")
        subprocess.run(
            [pandoc, str(source), "-o", str(output), "--split-level=1",
             "--lua-filter", str(filter_path)],
            check=True,
            capture_output=True,
            text=True,
        )
        with ZipFile(output) as archive:
            roots = [
                ElementTree.fromstring(archive.read(name))
                for name in archive.namelist()
                if name.startswith("EPUB/media/") and name.endswith(".svg")
            ]
    expected = "{http://www.w3.org/2000/svg}svg"
    assert len(roots) >= 2, roots
    assert all(root.tag == expected for root in roots), roots
    viewboxes = {root.attrib.get("viewBox") for root in roots}
    assert viewboxes == {"0 0 250 22", "0 0 190 10"}, viewboxes
    assert all("viewbox" not in root.attrib for root in roots), roots
    path_lengths = [
        element.attrib["pathLength"]
        for root in roots
        for element in root.iter()
        if "pathLength" in element.attrib
    ]
    assert path_lengths, roots
    assert not any(
        "pathlength" in element.attrib
        for root in roots
        for element in root.iter()
    ), roots


if __name__ == "__main__":
    filter_path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else FILTER
    test_epub_filter_preserves_internal_targets(filter_path)
    print(f"EPUB internal-link regression: OK ({filter_path.name})")
    test_epub_svg_media_preserves_semantics(filter_path)
    print("EPUB SVG semantics regression: OK")
