#!/usr/bin/env python3
"""Render the V2 primary figures from archived evidence as PDF, SVG, and PNG."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from reportlab.graphics import renderPDF, renderSVG, renderbase
from reportlab.pdfgen.canvas import Canvas

from common import REGULAR
from framework_and_pools import framework, pools
from mapping_and_hardware import hardware, mapping
from surrogate import surrogate
from validation_plots import coverage, performance


SOURCE = Path(__file__).resolve().parent
FINAL = SOURCE.parents[2] / 'handoff' / 'final'
FIGURES = {
    'F01': ('F01_research_framework', framework),
    'F02': ('F02_dataset_splits', pools),
    'F03': ('F03_surrogate_architecture', surrogate),
    'F04': ('F04_q1_performance', performance),
    'F05': ('F05_observed_coverage', coverage),
    'F08': ('F08_qubo_ising_mapping', mapping),
    'F09': ('F09_hardware_workflow', hardware),
}


def export(figure, stem: Path, rasterizer: str):
    pdf = stem.with_suffix('.pdf')
    # Keep ReportLab's implicit base fonts embedded alongside the displayed text.
    renderbase.STATE_DEFAULTS['fontName'] = REGULAR
    canvas = Canvas(str(pdf), pagesize=(figure.width, figure.height), invariant=1, initialFontName=REGULAR)
    canvas.setTitle(figure.title)
    renderPDF.draw(figure.drawing, canvas, 0, 0)
    canvas.showPage()
    canvas.save()

    svg = renderSVG.drawToString(figure.drawing)
    fallback = 'font-family: Bitstream Vera Sans, DejaVu Sans, sans-serif;'
    svg = svg.replace('font-family: Vera-Bold;', fallback + ' font-weight: bold;')
    svg = svg.replace('font-family: Vera;', fallback)
    stem.with_suffix('.svg').write_text(svg, encoding='utf-8')
    subprocess.run([rasterizer, '-r', '300', '-png', '-singlefile', str(pdf), str(stem)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=SOURCE.parent / 'exports')
    parser.add_argument('--figure', action='append', choices=FIGURES, help='Repeat to export a subset.')
    args = parser.parse_args()

    rasterizer = shutil.which('pdftoppm')
    if rasterizer is None:
        parser.error('pdftoppm is required on PATH to render the PNG exports.')
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for identifier in args.figure or FIGURES:
        filename, build = FIGURES[identifier]
        export(build(FINAL), args.output_dir / filename, rasterizer)
        print(f'{identifier} · {filename} (PDF, SVG, PNG)')


if __name__ == '__main__':
    main()
