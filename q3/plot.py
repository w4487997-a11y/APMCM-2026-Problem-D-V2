"""Render the Q3 V2 encoding and rank-retention comparison for pool 08."""

import json

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from q2.model import ROOT


def main():
    base = ROOT / 'experiments/q3'
    projected = json.loads((base / 'projection_08/run_manifest.json').read_bytes())['metrics']
    integer = json.loads((base / 'pool_08/precision_selection.json').read_bytes())['selected']
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'svg.fonttype': 'none',
                         'svg.hashsalt': 'q3-encoding', 'axes.spines.top': False, 'axes.spines.right': False})
    fig, (size, rank) = plt.subplots(1, 2, figsize=(8.8, 3.7), layout='constrained', gridspec_kw={'width_ratios': (1, 2)})
    blue, orange, green = '#165A7D', '#B65E37', '#4F7441'
    bars = size.bar((0, 1), (208, 107), color=(blue, orange), width=.55)
    size.bar_label(bars, padding=4)
    size.set(xticks=(0, 1), xticklabels=('Joint\nencoding', 'Pairwise\nprojection'), ylim=(0, 240), ylabel='Logical binary variables')
    for index, (label, data, color) in enumerate((('Joint, float', (100, 100, 100), blue),
            ('Pairwise, float', [100 * projected[f'top{k}_overlap'] for k in (10, 25, 50)], orange),
            ('Joint, adapted int8', [100 * integer[f'top{k}_overlap'] for k in (10, 25, 50)], green))):
        rank.bar(np.arange(3) + (index - 1) * .23, data, width=.21, color=color, label=label)
    rank.set(xticks=(0, 1, 2), xticklabels=('Top 10', 'Top 25', 'Top 50'), ylim=(0, 112), ylabel='Original ranking overlap (%)')
    handles, labels = rank.get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside upper center', ncols=3, frameon=False, fontsize=9)
    for axis in (size, rank):
        axis.grid(axis='y', color='#DDE6EB')
        axis.set_axisbelow(True)
    directory = base / 'figures'
    directory.mkdir(exist_ok=True)
    fig.savefig(directory / 'q3_precision_tradeoff.png', dpi=300)
    fig.savefig(directory / 'q3_precision_tradeoff.svg', metadata={'Date': None})


if __name__ == '__main__':
    main()
