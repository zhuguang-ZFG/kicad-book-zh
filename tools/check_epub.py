#!/usr/bin/env python3
"""Structural checks for the built EPUB: package entries and internal links."""
import posixpath
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "yuyu-book" / "dist" / "kicad-book-zh.epub"
REQUIRED = ("mimetype", "META-INF/container.xml", "EPUB/content.opf",
            "EPUB/nav.xhtml")


def epub_problems(epub: Path) -> list[str]:
    problems: list[str] = []
    if not epub.exists():
        return [f"{epub}: file is missing"]
    with ZipFile(epub) as archive:
        names = set(archive.namelist())
        for entry in REQUIRED:
            if entry not in names:
                problems.append(f"{entry}: missing package entry")
        if "mimetype" in names:
            mimetype = archive.read("mimetype").decode("ascii", "replace")
            if mimetype != "application/epub+zip":
                problems.append(f"mimetype: {mimetype!r}")
        if not any(name.startswith("EPUB/styles/") and name.endswith(".css")
                   for name in names):
            problems.append("EPUB/styles/: no stylesheet")

        documents = {}
        for name in sorted(names):
            if name.endswith((".xhtml", ".html", ".htm")):
                try:
                    documents[name] = BeautifulSoup(archive.read(name), "xml")
                except Exception as error:  # a broken document must fail the gate
                    problems.append(f"{name}: unparseable ({error})")
        if not documents:
            problems.append("EPUB: no XHTML documents")
            return problems

        links = 0
        for source, document in documents.items():
            for link in document.find_all("a", href=True):
                links += 1
                href = unquote(link["href"])
                parsed = urlsplit(href)
                if parsed.scheme or href.startswith("//"):
                    continue
                target = (
                    posixpath.normpath(posixpath.join(
                        posixpath.dirname(source), parsed.path))
                    if parsed.path else source
                )
                if target not in names:
                    problems.append(f"{source}: {href}: missing file")
                # Fragments inside non-XHTML assets (e.g. SVG) are skipped.
                elif (target in documents and parsed.fragment
                      and not documents[target].find(id=parsed.fragment)):
                    problems.append(f"{source}: {href}: missing fragment")
    if problems:
        return problems
    print(f"EPUB CHECK OK ({len(documents)} documents, {links} links)")
    return problems


def main(argv: list[str]) -> int:
    epub = Path(argv[1]).resolve() if len(argv) > 1 else DEFAULT
    problems = epub_problems(epub)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
