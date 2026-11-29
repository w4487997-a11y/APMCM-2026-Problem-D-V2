#!/usr/bin/env python3
"""Check the structure, body pagination, and fonts of an APMCM manuscript PDF."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


A4_WIDTH_PT = 595.276
A4_HEIGHT_PT = 841.890
TOLERANCE_PT = 1.0
BODY_HEADER = re.compile(r"\bPage\s*(\d+)\s*of\s*(\d+)\b")
FONT_FILES = ("/FontFile", "/FontFile2", "/FontFile3")
TOC_ENTRY = re.compile(
    r"^\\contentsline \{(?:section|subsection|subsubsection)\}.*\}\{(\d+)\}\{([^}]+)\}",
    re.MULTILINE,
)


def is_embedded(font) -> bool:
    subtype = font.get("/Subtype")
    if subtype == "/Type0":
        descendants = font.get("/DescendantFonts")
        if descendants is None:
            return False
        descendants = descendants.get_object()
        return bool(descendants) and all(is_embedded(item.get_object()) for item in descendants)
    if subtype == "/Type3":
        glyphs = font.get("/CharProcs")
        return glyphs is not None and bool(glyphs.get_object())

    descriptor = font.get("/FontDescriptor")
    return descriptor is not None and any(key in descriptor.get_object() for key in FONT_FILES)


def inspect_fonts(resources, seen: set[int]):
    """Include fonts in embedded figures with their own resource dictionaries."""
    if resources is None:
        return
    resources = resources.get_object()
    if id(resources) in seen:
        return
    seen.add(id(resources))

    font_resources = resources.get("/Font")
    if font_resources is not None:
        for name, reference in font_resources.get_object().items():
            font = reference.get_object()
            yield str(font.get("/BaseFont", name)), is_embedded(font)

    external_objects = resources.get("/XObject")
    if external_objects is not None:
        for reference in external_objects.get_object().values():
            external_object = reference.get_object()
            if external_object.get("/Subtype") == "/Form":
                yield from inspect_fonts(external_object.get("/Resources"), seen)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--toc", type=Path, help="Validate clickable contents links against the LaTeX TOC")
    args = parser.parse_args()

    try:
        from pypdf import PdfReader
    except ImportError:
        print("PDF validation requires an interpreter with pypdf.", file=sys.stderr)
        return 2

    if not args.pdf.is_file():
        print(f"Missing PDF: {args.pdf}", file=sys.stderr)
        return 2

    reader = PdfReader(str(args.pdf))
    if len(reader.pages) < 3:
        print("FAIL: expected at least a Summary Sheet, a contents page, and one body page")
        return 1

    errors = []
    extracted = []
    fonts = set()
    for page_number, page in enumerate(reader.pages, start=1):
        width = float(page.mediabox.width)
        height = float(page.mediabox.height)
        if abs(width - A4_WIDTH_PT) > TOLERANCE_PT or abs(height - A4_HEIGHT_PT) > TOLERANCE_PT:
            errors.append(f"page {page_number} is not A4: {width:.3f} x {height:.3f} pt")
        extracted.append(page.extract_text() or "")
        for font_name, embedded in inspect_fonts(page.get("/Resources"), set()):
            fonts.add(font_name)
            if not embedded:
                errors.append(f"page {page_number}: font {font_name} is not embedded")

    if "summary sheet" not in extracted[0].lower():
        errors.append("page 1 does not contain the Summary Sheet marker")
    if not re.search(r"^\s*contents\s*$", extracted[1], re.IGNORECASE | re.MULTILINE):
        errors.append("page 2 does not contain the contents heading")
    if not fonts:
        errors.append("no font resources found")

    headers = [BODY_HEADER.search(text) for text in extracted]
    body_start = next((index for index, header in enumerate(headers) if header), None)
    if body_start is None or body_start < 2:
        errors.append("could not locate the first numbered body page after the contents")
    else:
        body_length = len(headers) - body_start
        for position, header in enumerate(headers[body_start:], start=1):
            if header is None or tuple(map(int, header.groups())) != (position, body_length):
                errors.append(f"PDF page {body_start + position}: expected Page {position} of {body_length}")
            if not re.search(r"Team\s*#\s*apmcm26312030", extracted[body_start + position - 1]):
                errors.append(f"PDF page {body_start + position}: missing team header")

    if args.toc is not None and body_start is not None:
        if not args.toc.is_file():
            errors.append(f"could not open the LaTeX TOC: {args.toc}")
        else:
            entries = TOC_ENTRY.findall(args.toc.read_text(encoding="utf-8"))
            if not entries:
                errors.append("no numbered contents entries found")
            destinations = reader.named_destinations
            linked = set()
            for page in reader.pages[1:body_start]:
                for item in page.get("/Annots", []):
                    action = item.get_object().get("/A")
                    if action is not None and action.get_object().get("/S") == "/GoTo":
                        linked.add(str(action.get_object().get("/D")))
            for number, target in entries:
                destination = destinations.get(target)
                expected = body_start + int(number)
                if destination is None or target not in linked:
                    errors.append(f"missing clickable contents link: {target}")
                elif reader.get_destination_page_number(destination) + 1 != expected:
                    errors.append(f"contents link {target} does not land on PDF page {expected}")
            if entries and not errors:
                print(f"PASS: all {len(entries)} contents links match their printed page numbers")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    print(f"PASS: {args.pdf} has {len(reader.pages)} A4 pages, body begins on PDF page {body_start + 1}, "
          f"body pages run from 1 to {body_length}, and all {len(fonts)} fonts are embedded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
