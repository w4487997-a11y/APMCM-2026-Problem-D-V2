"""Research workflow and pool boundaries from the frozen V2.2 handoff."""

import csv
import json
import re
from pathlib import Path

from common import AMBER, AMBER_BG, BLUE, BLUE_BG, GRID, INK, MUTED, TEAL, TEAL_BG, WHITE, Figure


def _pool_rows(final: Path) -> dict[str, dict[str, str]]:
    with (final / 'evaluation/pool_truth_boundary.csv').open(encoding='utf-8-sig', newline='') as source:
        return {row['pool_code']: row for row in csv.DictReader(source)}


def _card(figure, x, y, width, title, lines, color, fill, *, accent_border=False):
    height = 22 + 14 * len(lines)
    figure.rect(x, y, width, height, fill=fill, stroke=color if accent_border else GRID, radius=5)
    figure.text(x + 12, y + 16, title, size=11, color=color, bold=True)
    for index, line in enumerate(lines):
        figure.text(x + 12, y + 31 + 14 * index, line, size=10)


def framework(final: Path) -> Figure:
    manifest = json.loads((final / 'FINAL_MANIFEST.json').read_text(encoding='utf-8'))
    dependency = json.loads((final / 'evaluation/q23_dependency_audit.json').read_text(encoding='utf-8'))
    pools_by_code = _pool_rows(final)

    model = manifest['formal_primary_model']
    if model['q1_artifact_sha256'] == model['q23_artifact_sha256']:
        raise ValueError('Expected separate frozen weights for Q1 and Q2/Q3')

    training_pools = ('02', '03')
    q1_fit, q23_fit = (
        ' + '.join(code for code in training_pools if pools_by_code[code][field] == 'True')
        for field in ('used_for_q1_fit', 'used_for_q23_fit')
    )
    if 'NON_INDEPENDENT_HISTORICAL_03' not in pools_by_code['03']['scientific_claim_boundary']:
        raise ValueError('Pool 03 selection history missing from the handoff')

    q2_pools = ' / '.join(dependency['q2'])
    q3_pools = ' / '.join(dependency['q3']['primary_pools'])

    figure = Figure('Overall research framework', 389)
    figure.text(18, 42, 'Frozen V2.2 workflow for composition screening and optimization', size=10, color=MUTED)
    figure.rect(18, 53, 444, 40, fill=WHITE, radius=5)
    figure.text(30, 69, 'Ordered composition (A, B, X)', size=11, bold=True)
    figure.text(30, 84, f"Shared architecture   {model['name']}", size=10)

    figure.line(240, 93, 240, 102, color=MUTED)
    figure.line(125, 102, 355, 102, color=MUTED)
    figure.arrow(125, 102, 125, 113)
    figure.arrow(355, 102, 355, 113)

    _card(figure, 18, 114, 214, 'Q1  Surrogate fit',
          (f'Fit weights on pool {q1_fit} only', '03 participated in model selection'), BLUE, BLUE_BG)
    _card(figure, 248, 114, 214, 'Q2/Q3  Surrogate refit',
          (f'Refit weights on pools {q23_fit}', 'Freeze a separate weight set'), TEAL, TEAL_BG)
    for center in (125, 355):
        figure.arrow(center, 164, center, 176)

    _card(figure, 18, 177, 214, 'Frozen point scores',
          ('Rank pool 04 by V-hat', 'Pool 04 has no public labels'), BLUE, BLUE_BG)
    _card(figure, 248, 177, 214, 'Frozen point scores',
          (f'V-hat for {q2_pools} and {q3_pools}',), TEAL, TEAL_BG)
    figure.arrow(125, 227, 125, 242, color=AMBER, dash=(3, 2))
    _card(figure, 18, 244, 214, 'Auxiliary risk diagnostics',
          ('Report empirical uncertainty', 'Keep the point-score ranking fixed'), AMBER, AMBER_BG, accent_border=True)

    figure.arrow(355, 213, 355, 225)
    _card(figure, 248, 226, 214, 'Exhaustive legal enumeration',
          ('Record the surrogate optimum',), TEAL, TEAL_BG)
    figure.arrow(355, 262, 355, 274)
    _card(figure, 248, 275, 214, 'QUBO and Ising encoding',
          ('Map frozen scores to solver inputs',), TEAL, TEAL_BG)
    figure.arrow(355, 311, 355, 323)
    _card(figure, 248, 324, 214, 'Audit returned samples',
          ('Decode and check masks and energy', 'Track local SA and SPQC separately'), TEAL, TEAL_BG)

    figure.line(18, 319, 232, 319, color=GRID)
    figure.text(18, 337, 'Evidence scope', size=11, bold=True)
    figure.text(18, 354, 'Surrogate ranking and solver reachability', size=10)
    figure.text(18, 370, 'Physical properties await validation', size=10)
    return figure


def _count(row: dict[str, str], key: str) -> int:
    return int(row[key])


def _candidate_pool(figure, y, title, full, blind):
    total = _count(full, 'total_rows')
    exact = _count(full, 'overlap_with_02_or_03')
    blind_count = _count(blind, 'total_rows')
    if exact + blind_count != total or _count(full, 'unlabeled_unknown_rows') != blind_count:
        raise ValueError(f"Pool {full['pool_code']} does not reconcile with blind pool {blind['pool_code']}")

    figure.text(18, y, f"{full['pool_code']}  {title}", size=11, bold=True)
    figure.text(462, y, f'{total:,} rows', size=10, align='end')
    exact_width = 444 * exact / total
    figure.rect(18, y + 7, exact_width, 13, fill=TEAL, stroke=TEAL)
    figure.rect(18 + exact_width, y + 7, 444 - exact_width, 13, fill=BLUE_BG, stroke=BLUE)
    figure.text(18, y + 35, f'{exact:,} exact matches', size=10, color=TEAL, bold=True)
    figure.text(462, y + 35, f"{blind['pool_code']}  {blind_count:,} rows, no public labels",
                size=10, color=BLUE, bold=True, align='end')


def pools(final: Path) -> Figure:
    rows = _pool_rows(final)
    reverse = re.search(r'([0-9,]+)/([0-9,]+) reverse A/B overlaps', rows['04']['scientific_claim_boundary'])
    if not reverse:
        raise ValueError('The archived reverse-overlap count is missing for Pool 04')
    reverse_count, reverse_total = (int(value.replace(',', '')) for value in reverse.groups())
    if reverse_total != _count(rows['04'], 'total_rows'):
        raise ValueError('The reverse-overlap denominator does not match Pool 04')
    for code in ('04', '11', '12'):
        if _count(rows[code], 'unlabeled_unknown_rows') != _count(rows[code], 'total_rows'):
            raise ValueError(f'Expected no public labels for pool {code}')

    figure = Figure('Dataset splits and overlap', 362)
    figure.text(18, 42, 'Composition overlap is measured against labeled pools 02 and 03.', size=10, color=MUTED)
    for x, code, lines, color, fill in (
        (18, '02', ('Q1 weight fit', 'Q2/Q3 refit input'), TEAL, TEAL_BG),
        (170, '03', ('Model selection', 'Q2/Q3 refit input'), TEAL, TEAL_BG),
        (322, '04', ('Q1 predictions', 'No public labels'), BLUE, BLUE_BG),
    ):
        _card(figure, x, 53, 140, f"{code}  /  {_count(rows[code], 'total_rows'):,} rows", lines, color, fill)

    _candidate_pool(figure, 127, 'Q2 full pool', rows['07'], rows['11'])
    _candidate_pool(figure, 181, 'Q3 full pool', rows['08'], rows['12'])

    figure.text(18, 245, 'Blind-pool overlap audit', size=11, bold=True)
    figure.rect(18, 254, 444, 76, fill=WHITE, radius=5)
    figure.text(30, 270, 'Pool', size=10, bold=True)
    figure.text(104, 270, 'Exact (A, B, X)', size=10, color=TEAL, bold=True)
    figure.text(283, 270, 'Reversed (B, A, X)', size=10, color=AMBER, bold=True)
    figure.line(29, 276, 451, 276)
    for y, code in ((291, '04'), (307, '11'), (323, '12')):
        total = _count(rows[code], 'total_rows')
        exact = _count(rows[code], 'overlap_with_02_or_03')
        figure.text(30, y, code, size=10, color=INK, bold=True)
        figure.text(104, y, f'{exact:,} / {total:,}', size=10)
        figure.text(283, y, f'{reverse_count:,} / {reverse_total:,}' if code == '04' else 'Not reported', size=10)

    figure.text(18, 348, 'Reversed matches flag related compositions and limit extrapolation claims.', size=10, color=MUTED)
    return figure
