"""Render the Q2 V2 solver and precision comparison."""

import json

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from q2.model import ROOT, read_rows


def main():
    base = ROOT / 'experiments/q2'
    configs = ('float', 'direct_int8', 'certified_int8')
    labels = ('Float', 'Direct\nint8', 'Optimum-\npreserving\nint8')
    pools = ('07', '11')
    summary = [json.loads((base / f'pool_{pool}/solver_summary.json').read_bytes())['summaries'] for pool in pools]
    ranks = [json.loads((base / f'pool_{pool}/precision_selection.json').read_bytes())['selected'] for pool in pools]
    direct = [next(r for r in read_rows(base / f'pool_{pool}/precision_sweep.csv')
                   if r['configuration'] == 'direct' and float(r['lambda']) == 2) for pool in pools]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'q2-precision'})
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.6), layout='constrained')
    series = [[100 * s[name]['feasibility_rate'] for name in configs] for s in summary]
    hits = [[s[name]['runs_with_hit'] for name in configs] for s in summary]
    overlap = [[100, 100 * float(d['top50_overlap']), 100 * r['top50_overlap']] for d, r in zip(direct, ranks)]
    for ax, groups, title, limit, digits in zip(axes, (series, hits, overlap),
            ('Legal samples (%)', 'Runs reaching the optimum (of 30)', 'Original Top-50 overlap (%)'),
            (48, 7, 116), (1, 0, 0)):
        for i, (values, color) in enumerate(zip(groups, ('#165A7D', '#BC663C'))):
            bars = ax.bar(np.arange(3) + (i - .5) * .34, values, width=.31, color=color, label=f'Pool {pools[i]}')
            ax.bar_label(bars, labels=[f'{v:.{digits}f}' for v in values], padding=2, fontsize=8)
        ax.set(xticks=np.arange(3), xticklabels=labels, ylim=(0, limit), title=title)
        ax.grid(axis='y', color='#DBE4EA')
        ax.set_axisbelow(True)
    handles, tags = axes[0].get_legend_handles_labels()
    fig.legend(handles, tags, loc='outside upper center', ncols=2, frameon=False)
    folder = base / 'figures'
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / 'q2_precision_tradeoff.png', dpi=300)
    fig.savefig(folder / 'q2_precision_tradeoff.svg', metadata={'Date': None})


if __name__ == '__main__':
    main()
