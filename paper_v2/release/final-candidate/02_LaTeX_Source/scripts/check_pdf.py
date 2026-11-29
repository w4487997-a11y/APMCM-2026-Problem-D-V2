#!/usr/bin/env python3
"""Check the page structure, fonts, and contents links of the manuscript PDF."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


A4_WIDTH_PT = 595.276
A4_HEIGHT_PT = 841.890
TOLERANCE_PT = 1.0
BODY_HEADER = re.compile(r"\bPage\s*(\d+)\s*of\s*(\d+)\b")
APPENDIX_HEADER = re.compile(r"\bPage\s*A-(\d+)\s*of\s*A-(\d+)\b")
TEAM_HEADER = re.compile(r"Team\s*#\s*apmcm26312030")
FONT_FILES = ("/FontFile", "/FontFile2", "/FontFile3")
TOC_ENTRY = re.compile(
    r"^\\contentsline \{(?:section|subsection|subsubsection)\}.*\}\{(\d+|A-\d+)\}\{([^}]+)\}",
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
        page_text = page.extract_text() or ""
        if len(re.sub(r"\s+", "", page_text)) < 80:
            errors.append(f"page {page_number} has too little visible text to be a manuscript page")
        extracted.append(page_text)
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

    body_start = next((i for i, value in enumerate(extracted) if BODY_HEADER.search(value)), None)
    appendix_start = next((i for i, value in enumerate(extracted) if APPENDIX_HEADER.search(value)), None)
    if body_start is None or body_start < 2:
        errors.append("could not locate the first numbered body page after the contents")
    if appendix_start is None or body_start is None or appendix_start <= body_start:
        errors.append("could not locate Appendix A after the body and references")
    if body_start is not None and appendix_start is not None:
        for start, end, header in (
            (body_start, appendix_start, BODY_HEADER),
            (appendix_start, len(extracted), APPENDIX_HEADER),
        ):
            length = end - start
            for position, value in enumerate(extracted[start:end], start=1):
                match = header.search(value)
                if match is None or tuple(map(int, match.groups())) != (position, length):
                    errors.append(f"PDF page {start + position}: incorrect page counter")
        if appendix_start - body_start > 25:
            errors.append("numbered body and references together exceed 25 pages")
    for page_number, value in enumerate(extracted, start=1):
        if not TEAM_HEADER.search(value):
            errors.append(f"PDF page {page_number}: missing team identifier")
    if not any("TimesNewRomanPSMT" in name for name in fonts):
        errors.append("Times New Roman is missing")
    if not any("Menlo-Regular" in name for name in fonts):
        errors.append("Menlo is missing from the source excerpts")

    if args.toc is not None and body_start is not None and appendix_start is not None:
        if not args.toc.is_file():
            errors.append(f"could not open the LaTeX TOC: {args.toc}")
        else:
            entries = TOC_ENTRY.findall(args.toc.read_text(encoding="utf-8"))
            if not entries:
                errors.append("no numbered contents entries found")
            if sum(number == "A-1" for number, _ in entries) != 1:
                errors.append("expected one Appendix A entry with printed page A-1")
            destinations = reader.named_destinations
            linked = set()
            for page in reader.pages[1:body_start]:
                for item in page.get("/Annots", []):
                    action = item.get_object().get("/A")
                    if action is not None and action.get_object().get("/S") == "/GoTo":
                        linked.add(str(action.get_object().get("/D")))
            for number, target in entries:
                destination = destinations.get(target)
                start = appendix_start if number.startswith("A-") else body_start
                expected = start + int(number.removeprefix("A-"))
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
          f"numbered body and references have {appendix_start - body_start} pages, "
          f"Appendix A has {len(reader.pages) - appendix_start} pages, and all {len(fonts)} fonts are embedded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
