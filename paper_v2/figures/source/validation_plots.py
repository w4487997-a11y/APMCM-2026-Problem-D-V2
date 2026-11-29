"""F04 and F05. Plot frozen performance and empirical coverage records."""

import json
from pathlib import Path

from common import AMBER, AMBER_BG, BLUE, BLUE_BG, GRID, INK, MUTED, TEAL, TEAL_BG, WHITE, Figure


def performance(final: Path) -> Figure:
    """Compare the same 02 evaluation protocol and separate the historical 03 row."""
    data = json.loads((final / 'evaluation/formal_model_selection_evidence.json').read_text(encoding='utf-8'))
    cv = data['cv_02_3split_comparison']
    history = data['historical_03_frozen_evaluation']
    history_metrics = history['PlanC_C5__bag5_official_V_hat']['subspaces']['ALL_02']
    figure = Figure('Surrogate performance on set 02', 326)
    figure.text(18, 45, 'Three grouped five-fold splits on 02: 42, 1729, and 31415', color=MUTED)

    models = (
        ('PlanC_C5__bag5_V2_formal', 'PlanC_C5__bag5', 'Primary, 5 ensemble seeds', BLUE),
        ('V21_C5_bag7', 'V21_C5_bag7', 'Supplement, 7 ensemble seeds', TEAL),
        ('V21_A1_58d_bag7', 'V21_A1_58d_bag7', 'Supplement, 58 features', TEAL),
        ('C_noD4_57d_bag5', 'C_noD4_57d_bag5', 'D4 ablation, 57 features', AMBER),
    )
    panels = (
        (177, 'Global MAE', 'mae', (0, 1, 2, 3), 'Lower is better'),
        (273, 'Low-V MAE', 'low_V_mae', (0, 3, 6, 9), 'Lower is better'),
        (369, 'Scr', 'screening_score', (0, 0.25, 0.5, 0.75, 1), 'Higher is better'),
    )
    figure.rect(18, 89, 444, 29, fill=BLUE_BG, stroke=None, radius=3)
    for index, (key, name, note, color) in enumerate(models):
        y = 101 + index * 31
        figure.text(22, y, name, bold=True)
        figure.text(22, y + 13, note, size=9.5, color=MUTED)
        metrics = cv[key]['ALL_02']
        for left, _, field, ticks, _ in panels:
            value = metrics[field]
            figure.rect(left, y + 6, 83, 4, fill=GRID, stroke=None)
            figure.rect(left, y + 6, 83 * value / ticks[-1], 4, fill=color, stroke=None)
            figure.text(left + 83, y + 1, f'{value:.4f}', size=10, color=INK, align='end')

    for left, name, _, ticks, direction in panels:
        figure.text(left, 70, name, bold=True)
        figure.text(left, 83, direction, size=9.5, color=MUTED)
        figure.line(left, 215, left + 83, 215, color=MUTED, width=0.7)
        # Use only endpoints on the bounded fraction scale to avoid crammed axis labels.
        displays = (ticks[0], ticks[-1]) if name == 'Scr' else ticks
        for tick in displays:
            x = left + 83 * tick / ticks[-1]
            figure.line(x, 215, x, 219, color=MUTED, width=0.7)
            figure.text(x, 230, f'{tick:g}', size=9.5, color=MUTED, align='middle')

    figure.text(18, 249, 'MAE is dimensionless. Low-V selects true V < 5.', size=9.5, color=MUTED)
    figure.text(18, 262, 'Scr is the mean of top-25 and top-50 overlap fractions.', size=9.5, color=MUTED)
    figure.rect(18, 274, 444, 37, fill=AMBER_BG, stroke=None, radius=4)
    figure.text(23, 289, '03 historical replay', bold=True, color=AMBER)
    figure.text(23, 303, 'Primary C5 on the selection set', size=9.5, color=MUTED)
    for left, _, field, _, _ in panels:
        figure.text(left + 83, 297, f'{history_metrics[field]:.4f}', size=10, align='end')

    return figure


def coverage(final: Path) -> Figure:
    """Plot archived coverage, preserving the individual 02 holdout evaluations."""
    oof = json.loads((final / 'uncertainty/conformal_02_validation.json').read_text(encoding='utf-8'))
    holdout = json.loads((final / 'uncertainty/independent_conformal_audit.json').read_text(encoding='utf-8'))
    oof_subgroups = oof['subgroup_3split_mean']
    draws = holdout['q1_02_independent_split_conformal_3seeds']
    q23 = holdout['q23_02plus03_independent_split_conformal']
    figure = Figure('Observed interval coverage', 328)

    figure.circle(22, 44, 3.6, fill=BLUE)
    figure.text(30, 48, 'Overall', size=9.5)
    figure.rect(86, 40.5, 7, 7, fill=AMBER, stroke=None)
    figure.text(101, 48, 'True low tail (true V < 5)', size=9.5)
    figure.line(237, 44, 255, 44, color=TEAL, width=1.2, dash=[4, 3])
    figure.text(262, 48, f'{oof["target_coverage"]:.0%} target', size=9.5)

    left, right = 167, 331

    def position(proportion):
        return left + (proportion - 0.75) / 0.25 * (right - left)

    figure.rect(18, 126, 444, 107, fill=TEAL_BG, stroke=None, radius=4)
    figure.text(18, 73, 'Evaluation / row counts', bold=True, size=9.5)
    figure.text(left, 70, 'Coverage (%)', bold=True, size=9.5)
    figure.text(396, 73, 'Overall', bold=True, size=9.5, align='end')
    figure.text(455, 73, 'Low tail', bold=True, size=9.5, align='end')
    for percent in range(75, 101, 5):
        x = position(percent / 100)
        is_target = percent == round(100 * oof['target_coverage'])
        figure.text(x, 83, percent, size=9.5, color=TEAL if is_target else MUTED, align='middle')
        figure.line(x, 89, x, 267, color=TEAL if is_target else GRID,
                    width=1.2 if is_target else 0.7, dash=[4, 3] if is_target else None)

    def row(y, label, overall, low_tail, summary=True):
        figure.text(22 if summary else 31, y + 4, label, size=10 if summary else 9.5,
                    color=INK if summary else MUTED, bold=summary)
        x_overall, x_low = position(overall), position(low_tail)
        radius = 3.6 if summary else 2.6
        figure.line(x_low, y, x_overall, y, color=MUTED, width=0.65)
        marker_fill = BLUE if summary else WHITE
        low_fill = AMBER if summary else WHITE
        figure.circle(x_overall, y, radius, fill=marker_fill, stroke=BLUE)
        figure.rect(x_low - radius, y - radius, 2 * radius, 2 * radius, fill=low_fill, stroke=AMBER)
        figure.text(396, y + 4, f'{overall:.2%}', size=9.5, color=BLUE, bold=summary, align='end')
        figure.text(455, y + 4, f'{low_tail:.2%}', size=9.5, color=AMBER, bold=summary, align='end')

    row(101, '02 OOF mean', oof['marginal_3split_mean']['normalized_cov'],
        oof_subgroups['V_true_lt_5']['normalized_cov'])
    overall_n = oof_subgroups['ALL_02']['count_mean']
    low_n = oof_subgroups['V_true_lt_5']['count_mean']
    figure.text(22, 118, f'{overall_n:,.0f} / {low_n:,.0f} per run', size=9.5, color=MUTED)

    row(140, '02 group holdout mean', holdout['q1_02_mean_overall_cov'], holdout['q1_02_mean_V_true_lt_5_cov'])
    figure.text(22, 157, 'Mean of three evaluations:', size=9.5, color=MUTED)
    for y, draw in zip((173, 196, 219), draws, strict=True):
        overall, low = draw['overall'], draw['V_true_lt_5']
        label = f'{draw["group_seed"]}: {overall["n"]:,} / {low["n"]:,}'
        row(y, label, overall['cov'], low['cov'], summary=False)

    row(246, '02+03 group holdout', q23['overall']['cov'], q23['V_true_lt_5']['cov'])
    figure.text(22, 263, f'{q23["overall"]["n"]:,} / {q23["V_true_lt_5"]["n"]:,} rows', size=9.5, color=MUTED)

    figure.text(18, 285, 'Denominators are overall / true-low-tail rows. Repeated evaluations are averaged.',
                size=9.5, color=MUTED)
    figure.text(18, 299, 'OOF is empirical. Group isolation alone does not establish row exchangeability.',
                size=9.5, color=MUTED)
    figure.text(18, 313, 'Archived holdouts use the nominal rank + 1. Ties can give the same value.',
                size=9.5, color=MUTED)

    return figure
