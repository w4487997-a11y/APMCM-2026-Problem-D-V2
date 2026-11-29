"""F03. Show the frozen head aggregation and the signed truth-gap formula."""

import json
import re
from pathlib import Path

from common import AMBER, AMBER_BG, BLUE, BLUE_BG, INK, MUTED, TEAL, TEAL_BG, Figure


def surrogate(final: Path):
    record = json.loads((final / 'FINAL_MANIFEST.json').read_text(encoding='utf-8'))
    model = record['formal_primary_model']
    formulas = (final / 'paper/MATHEMATICAL_FORMULAS.md').read_text(encoding='utf-8')
    gap = re.search(r'GapPen\}\(g\) = H\(([\d.]+) - g\) \+ H\(g - ([\d.]+)\)', formulas)
    heads = re.search(r'的 (\d+) 个模型头', formulas)
    if gap is None or heads is None or '7.84' not in formulas:
        raise ValueError('Review F03 against the current mathematical formulas.')
    lower, upper = gap.groups()

    figure = Figure('Frozen Q1 surrogate and band-gap penalty', 394)
    figure.text(18, 47, f"{model['name']}  ·  Ordered composition (A, B, X)", color=MUTED)

    figure.rect(18, 62, 131, 105, fill=BLUE_BG, stroke=BLUE)
    figure.text(30, 83, 'Feature vector', bold=True, color=BLUE)
    figure.text(30, 104, f"{model['features']} nominal features")
    figure.text(30, 121, 'Element properties')
    figure.text(30, 138, 'and site encodings')

    figure.arrow(150, 115, 170, 115, color=BLUE)
    figure.rect(171, 62, 157, 105, fill=BLUE_BG, stroke=BLUE)
    figure.text(183, 83, f'{heads.group(1)} heads per seed', bold=True, color=BLUE)
    figure.text(183, 104, 'P(g > 0), formation energy')
    figure.text(183, 121, 'Positive-gap regression')
    figure.text(183, 138, 'VBM and CBM in each')
    figure.text(183, 153, 'gap regime (0 or >0)')

    figure.arrow(329, 115, 349, 115, color=TEAL)
    figure.rect(350, 62, 112, 105, fill=TEAL_BG, stroke=TEAL)
    figure.text(361, 83, 'Mean each head', bold=True, color=TEAL)
    figure.text(361, 104, f"over {len(model['seeds'])} seeds")
    figure.text(361, 121, 'before assembling')
    figure.text(361, 138, 'the point score')

    figure.line(249, 167, 249, 182, color=BLUE, dash=[3, 2])
    figure.line(249, 182, 126, 182, color=BLUE, dash=[3, 2])
    figure.arrow(126, 182, 126, 195, color=BLUE, dash=[3, 2])
    figure.arrow(406, 167, 406, 195, color=TEAL)
    figure.rect(18, 195, 215, 56, fill=BLUE_BG, stroke=BLUE)
    figure.text(30, 216, 'Auxiliary diagnostics', bold=True, color=BLUE)
    figure.text(30, 235, 'Assemble per-seed scores for spread.')
    figure.rect(247, 195, 215, 56, fill=TEAL_BG, stroke=TEAL)
    figure.text(259, 216, 'Formal screening rank', bold=True, color=TEAL)
    figure.text(259, 235, 'Rank by the frozen V_hat point score.')

    figure.text(18, 275, 'Band-gap penalty terms', size=12, bold=True)
    figure.rect(18, 285, 215, 79, fill=AMBER_BG, stroke=AMBER)
    figure.text(30, 305, 'Signed ground-truth gap g (eV)', bold=True, color=AMBER)
    figure.text(30, 324, f'GapPen(g) = H({lower} − g) + H(g − {upper})', size=9.6)
    figure.text(30, 341, 'g = 0 gives 7.84. For g < 0, the', size=9.6)
    figure.text(30, 356, 'signed penalty exceeds 7.84.', size=9.6)

    figure.rect(247, 285, 215, 79, fill=TEAL_BG, stroke=TEAL)
    figure.text(259, 305, 'Frozen surrogate mixture', bold=True, color=TEAL)
    figure.text(259, 324, '(1 − p) × 7.84 + p × GapPen(g+)', size=9.6)
    figure.text(259, 341, 'p = mean P(g > 0) over seeds.', size=9.6)
    figure.text(259, 356, 'g+ = max(0, conditional gap output).', size=9.6)
    figure.text(18, 383, 'H(d) = [max(0, d) / 0.5 eV]². Public 02/03 labels contained no negative gaps.',
                size=9.5, color=MUTED)
    return figure
