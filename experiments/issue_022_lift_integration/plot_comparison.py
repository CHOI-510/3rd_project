"""Render the Issue 22 comparison from the archived measurement CSV files."""
import csv
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent


def read(run):
    with (ROOT / run / 'measurements.csv').open(newline='') as file:
        return list(csv.DictReader(file))


baseline = read('run_001_baseline')
fixed = read('run_002_after_fix')
fig, axs = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True, sharey=True)
for ax, lift in zip(axs, ('lift_1', 'lift_2')):
    b = [row for row in baseline if row['series'] == lift and row['base_z_m']]
    f = [row for row in fixed if row['lift'] == lift]
    first = next(i for i, row in enumerate(f) if float(row['target_m']) > 0.02)
    end = next(i for i, row in enumerate(f[first + 1:], first + 1)
               if float(row['target_m']) < 0.40 and float(f[i - 1]['target_m']) >= 0.40)
    f = f[max(0, first - 1):end]
    ax.plot([float(r['wall_s']) - 2.007 for r in b],
            [float(r['carriage_z_m']) - float(r['base_z_m']) for r in b],
            label=f'Baseline carriage delta (n={len(b)})')
    ax.plot([float(r['wall_s']) - float(f[0]['wall_s']) for r in f],
            [float(r['q_m']) for r in f], label=f'Fixed joint position (n={len(f)})')
    ax.axhline(0.45, color='grey', linestyle='--', label='Raise goal')
    ax.axvline(30, color='firebrick', linestyle=':', label='Baseline timeout')
    ax.set(ylabel=f'{lift} displacement [m]', ylim=(-0.025, 0.485))
    ax.grid(alpha=0.25)
    ax.legend(loc='center right', fontsize=8)
axs[-1].set(xlabel='Wall time since first raise [s]')
fig.suptitle('Issue 22 | run_001_baseline and run_002_after_fix | GPU B')
fig.tight_layout()
for extension in ('png', 'svg'):
    output = ROOT / f'lift_comparison.{extension}'
    fig.savefig(output, dpi=300)
    if extension == 'svg':
        output.write_text('\n'.join(line.rstrip() for line in output.read_text().splitlines()) + '\n')
