"""Prior mapping audits and SPQC receipts for paper figures F08 and F09."""

import csv
import json
import re
from pathlib import Path

from common import AMBER, AMBER_BG, BLUE, BLUE_BG, GRID, INK, MUTED, TEAL, TEAL_BG, WHITE, Figure


GAP16_ARCHIVE = Path('experiments/q3/hardware_followup/a1_b6_g-3_u-1_b0_x2')


def _json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def _csv(path: Path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def _receipt(repo: Path, pool: str):
    return _json(repo / GAP16_ARCHIVE / 'apmcm_q3_gap16_b6' / f'pool_{pool}'
                 / 'spqc_hardware' / 'spqc_summary.json')


def mapping(final: Path):
    """Draw the sign and recovery convention with three separately scoped checks."""
    repo = final.parents[1]
    q2 = _json(repo / 'experiments/q2/pool_07/ising_mapping.json')
    historical = _json(repo / 'experiments/q3/pool_12/ising_mapping.json')
    tolerance = _json(repo / 'experiments/q3/pool_12/q3_energy_audit.json')['absolute_tolerance']
    certificate = _json(repo / GAP16_ARCHIVE / 'certificate.json')['08']
    receipt = _receipt(repo, '08')
    low, high = certificate['minimum_coefficient'], certificate['maximum_coefficient']

    figure = Figure('QUBO-to-Ising energy mapping', 307)
    for x, label in ((18, 'Binary QUBO'), (173, 'Augmented spins'), (328, 'Ising matrix')):
        figure.rect(x, 42, 134, 65, fill=BLUE_BG, stroke=None, radius=5)
        figure.text(x + 10, 60, label, size=10.5, color=BLUE, bold=True)
    figure.arrow(153, 75, 172, 75)
    figure.arrow(308, 75, 327, 75)
    figure.text(28, 79, 'E_Q = x^T Q x + offset', size=9.5)
    figure.text(28, 96, 'Upper triangular Q', size=9.5, color=MUTED)
    figure.text(183, 79, 's = (2x - 1, +1)', size=9.5)
    figure.text(183, 96, 'Decode via s_i s_ref', size=9.5, color=MUTED)
    figure.text(338, 79, 'E_I = -s^T J s', size=9.5)
    figure.text(338, 96, 'Symmetric, zero diagonal', size=9.5, color=MUTED)
    figure.text(18, 123, 'x_i = (s_i s_ref + 1) / 2', size=9.5)
    figure.text(462, 123, f"Reference index (0-based)   Q2 {q2['reference_index']}   /   Q3 {historical['reference_index']}",
                size=9.5, color=MUTED, align='end')

    figure.rect(18, 137, 215, 140, fill=WHITE, radius=5)
    figure.text(29, 154, 'Historical Pool 12 | float mapping', size=10.5, color=BLUE, bold=True)
    figure.text(29, 169, f"{historical['checks']:,} legal states", size=9.5, color=MUTED)
    figure.text(29, 186, 'E_Q = E_I + bias + offset', size=9.5)
    figure.text(29, 202, f"Bias {historical['bias']:,.4f}  |  Offset {historical['offset']:g}", size=9.5)
    figure.line(29, 211, 222, 211)
    figure.text(29, 226, 'Max. SDK vs direct Ising difference', size=9.5, color=MUTED)
    figure.text(29, 240, repr(historical['maximum_sdk_residual']), size=10, bold=True)
    figure.text(29, 255, 'Max. QUBO round-trip difference', size=9.5, color=MUTED)
    figure.text(29, 269, repr(historical['maximum_qubo_residual']), size=10, bold=True)

    figure.rect(247, 137, 215, 140, fill=TEAL_BG, stroke=None, radius=5)
    figure.text(258, 154, 'Gap16 | integer receipt', size=10.5, color=TEAL, bold=True)
    figure.text(258, 169, f"{receipt['raw_samples']} spin vectors in one shared batch", size=9.5, color=MUTED)
    figure.text(258, 186, 'E_Q = E_I / 16 + bias + offset', size=9.5)
    figure.text(258, 202, f'J entries {low} to {high}  |  int8: -128 to 127', size=9.5)
    figure.line(258, 211, 451, 211)
    figure.text(258, 226, 'Max. recomputed vs reported energy', size=9.5, color=MUTED)
    figure.text(258, 240, repr(receipt['max_reported_energy_diff']), size=10, bold=True)
    figure.text(258, 255, 'Pool 08 and Pool 12 use the same batch', size=9.5, color=MUTED)
    figure.text(18, 290, f'Historical floating-point audit tolerance  {tolerance:.0e}', size=9.5, color=MUTED)
    return figure


def hardware(final: Path):
    """Draw execution lanes, the four-task ledger and the shared gap16 decode."""
    repo = final.parents[1]
    ledger = sorted(_csv(final / 'quantum/spqc_hardware_ledger.csv'), key=lambda row: int(row['task_order']))
    gap16 = next(row for row in ledger if row['task_name'] == 'apmcm_q3_gap16_b6')
    timing = next(row for row in _csv(final / 'quantum/timing_and_cost_breakdown.csv')
                  if row['stage_scope'] == 'Q3_08_12_SPQC_gap16')
    observed = {scope: value for value, scope in re.findall(
        r'(\d+(?:\.\d+)?) \((platform|SDK)\)', timing['spqc_wall_poll_s']
    )}
    receipt_08, receipt_12 = _receipt(repo, '08'), _receipt(repo, '12')
    hit = receipt_08['best_legal_candidate']
    other_hit = receipt_12['best_legal_candidate']
    if (receipt_08['raw_spins_sha256'] != receipt_12['raw_spins_sha256']
            or receipt_08['raw_samples'] != receipt_12['raw_samples']
            or (hit['sample_index'], hit['id']) != (other_hit['sample_index'], other_hit['id'])):
        raise ValueError('Gap16 decoding archives disagree on the shared batch or hit')
    missing = [row['task_order'] for row in ledger if row['platform_task_id'].startswith('NULL_')
               and row['device'].startswith('NULL_')]

    figure = Figure('Local SA and SPQC workflow', 431)
    lanes = (
        ('Local SA', 'Read matrix / run SA / decode samples', BLUE, BLUE_BG),
        ('SDK client', 'Check matrix precision / submit / poll / decode', AMBER, AMBER_BG),
        ('SPQC platform', 'Receive task / evolve spins / return batch', TEAL, TEAL_BG),
    )
    for y, (label, workflow, accent, tint) in zip((39, 66, 93), lanes, strict=True):
        figure.rect(18, y, 444, 23, fill=tint, stroke=None, radius=4)
        figure.text(29, y + 15, label, size=10, color=accent, bold=True)
        figure.text(151, y + 15, workflow, size=9.5)

    figure.text(18, 135, f'{len(ledger)} archived SPQC tasks', size=11, bold=True)
    for x, label in ((29, 'Task'), (222, 'Platform device'), (363, 'Legal'), (408, 'Proxy hits')):
        figure.text(x, 152, label, size=9.5, color=MUTED, bold=True)
    figure.line(18, 158, 462, 158)
    for index, row in enumerate(ledger):
        y = 173 + 19 * index
        task_number = row['task_order']
        is_gap16 = row is gap16
        display = 'Q3 gap16 (08 and 12)' if is_gap16 else row['role'].split(' (', 1)[0]
        device = 'Unreported' if task_number in missing else row['device']
        if is_gap16:
            figure.rect(18, y - 13, 444, 19, fill=TEAL_BG, stroke=None, radius=3)
        figure.text(29, y, task_number, size=9.5, color=MUTED)
        figure.text(49, y, display, size=9.5, bold=is_gap16)
        figure.text(222, y, device, size=9.5, bold=is_gap16)
        if is_gap16:
            figure.text(363, y, 'Shared decode', size=9.5, color=TEAL, bold=True)
        else:
            figure.text(363, y, f"{row['legal_samples']}/{row['raw_samples']}", size=9.5)
            figure.text(432, y, row['oracle_hits'], size=9.5)
    figure.text(18, 247, f"Device and platform task ID unreported for tasks {', '.join(missing)}.",
                size=9.5, color=MUTED)

    figure.text(18, 268, 'Gap16 shared decode', size=11, bold=True)
    figure.rect(18, 282, 142, 66, fill=TEAL_BG, stroke=None, radius=5)
    figure.text(29, 308, 'One returned batch', size=10.5, color=TEAL, bold=True)
    figure.text(29, 328, f"{receipt_08['raw_samples']} spin vectors", size=9.5)
    figure.line(160, 315, 175, 315, color=TEAL)
    figure.line(175, 298, 175, 332, color=TEAL)
    for y, receipt in ((282, receipt_08), (316, receipt_12)):
        figure.arrow(175, y + 16, 189, y + 16, color=TEAL)
        figure.rect(189, y, 128, 32, fill=WHITE, radius=4)
        figure.text(200, y + 13, f"Pool {receipt['pool']} mask", size=9.5, bold=True)
        figure.text(200, y + 26, f"{receipt['legal_samples']}/{receipt['raw_samples']} legal", size=9.5)
    figure.line(317, 298, 331, 298, color=TEAL)
    figure.line(317, 332, 331, 332, color=TEAL)
    figure.line(331, 298, 331, 332, color=TEAL)
    figure.arrow(331, 315, 346, 315, color=TEAL)
    figure.rect(346, 282, 116, 66, fill=TEAL_BG, stroke=None, radius=5)
    figure.text(356, 300, 'Same proxy hit', size=10.5, color=TEAL, bold=True)
    figure.text(356, 317, f"Sample index {hit['sample_index']}", size=9.5)
    figure.text(356, 333, f"Candidate {hit['id']}", size=9.5)

    figure.text(18, 373, 'Gap16 timing scopes', size=11, bold=True)
    timers = (
        ('Device per evolution', f"{timing['spqc_single_evolution_ms']} ms"),
        ('Platform wall time', f"{observed['platform']} s"),
        ('SDK observation', f"{observed['SDK']} s"),
    )
    for x, (label, value) in zip((18, 169, 320), timers, strict=True):
        figure.rect(x, 383, 142, 34, fill=WHITE, radius=4)
        figure.text(x + 10, 396, label, size=9.5, color=MUTED)
        figure.text(x + 10, 410, value, size=10.5, bold=True)
    return figure
