"""Shared typography and vector primitives for the V2 paper figures."""

from math import atan2, cos, pi, sin
from pathlib import Path

import reportlab
from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


INK = '#182b40'
MUTED = '#526579'
GRID = '#d3dee8'
BLUE = '#315a92'
BLUE_BG = '#edf3fb'
TEAL = '#14736c'
TEAL_BG = '#e8f4f1'
AMBER = '#88501d'
AMBER_BG = '#fbf2e6'
WHITE = '#ffffff'

_FONT_DIR = Path(reportlab.__file__).parent / 'fonts'
REGULAR = 'Vera'
BOLD = 'Vera-Bold'
pdfmetrics.registerFont(TTFont(REGULAR, str(_FONT_DIR / 'Vera.ttf')))
pdfmetrics.registerFont(TTFont(BOLD, str(_FONT_DIR / 'VeraBd.ttf')))


def _color(value):
    return HexColor(value) if value is not None else None


class Figure:
    """Vector drawing in points, with the origin at the upper left."""

    def __init__(self, title, height, width=480):
        self.title = title
        self.height = height
        self.width = width
        self.drawing = Drawing(width, height)
        self.rect(0, 0, width, height, fill=WHITE, stroke=None)
        self.text(18, 25, title, size=15, bold=True)

    def text(self, x, y, value, size=10, color=INK, bold=False, align='start'):
        self.drawing.add(String(x, self.height - y, str(value), fontName=BOLD if bold else REGULAR,
                                fontSize=size, fillColor=_color(color), textAnchor=align))

    def rect(self, x, y, w, h, fill=WHITE, stroke=GRID, radius=0, width=1):
        self.drawing.add(Rect(x, self.height - y - h, w, h, rx=radius, ry=radius,
                              fillColor=_color(fill), strokeColor=_color(stroke), strokeWidth=width))

    def line(self, x1, y1, x2, y2, color=GRID, width=1, dash=None):
        self.drawing.add(Line(x1, self.height - y1, x2, self.height - y2,
                              strokeColor=_color(color), strokeWidth=width, strokeDashArray=dash))

    def arrow(self, x1, y1, x2, y2, color=MUTED, width=1, dash=None):
        angle = atan2(y2 - y1, x2 - x1)
        tip_length = 6
        base_x = x2 - cos(angle) * (tip_length - 1)
        base_y = y2 - sin(angle) * (tip_length - 1)
        self.line(x1, y1, base_x, base_y, color, width, dash)
        tip = [x2, self.height - y2]
        for side in (-pi / 6, pi / 6):
            tip.extend((x2 - tip_length * cos(angle + side),
                        self.height - y2 + tip_length * sin(angle + side)))
        self.drawing.add(Polygon(tip, fillColor=_color(color), strokeColor=None))

    def circle(self, x, y, r, fill=INK, stroke=None, width=1):
        self.drawing.add(Circle(x, self.height - y, r, fillColor=_color(fill), strokeColor=_color(stroke),
                                strokeWidth=width))
