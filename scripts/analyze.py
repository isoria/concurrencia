#!/usr/bin/env python3
"""Recalculate IEEE paper results from the preserved CSV; no pre-written numeric results."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon


def quantile(x, p):
    return float(np.percentile(np.array(x, dtype=float), p, method='linear'))


def bootstrap_paired_median_delta(d, reps=10000, seed=20261123):
    rng = np.random.default_rng(seed)
    # Difference between paired observed durations for each block.
    boot = np.empty(reps, dtype=float)
    for i in range(reps):
        boot[i] = np.median(d[rng.integers(0, len(d), size=len(d))])
    return quantile(boot, 2.5), quantile(boot, 97.5)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--infile', default='data/measurements.csv')
    ap.add_argument('--outdir', default='results')
    ap.add_argument('--seed', type=int, default=20261123)
    args = ap.parse_args()
    dest = Path(args.outdir)
    dest.mkdir(parents=True, exist_ok=True)
    with open(args.infile, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    assert rows and all(r['response_valid'] == 'true' and r['phase'] == 'measured' for r in rows), 'Invalid or missing responses'
    sizes = sorted({int(r['n_dependencies']) for r in rows})
    conditions = ['S', 'P4', 'P8']
    data = {}
    summaries, comparisons = [], []
    for n in sizes:
        data[n] = {}
        for condition in conditions:
            subset = [r for r in rows if int(r['n_dependencies']) == n and r['condition'] == condition]
            blocks = [int(r['block']) for r in subset]
            assert len(blocks) == len(set(blocks)), 'Duplicate blocks'
            d = {int(r['block']): float(r['duration_ms']) for r in subset}
            data[n][condition] = d
            values = np.array(list(d.values()), dtype=float)
            summaries.append({'n_dependencies': n, 'condition': condition, 'n': len(values),
                'median_ms': float(np.median(values)), 'p95_ms': quantile(values, 95),
                'p99_ms': quantile(values, 99), 'min_ms': float(values.min()),
                'max_ms': float(values.max()), 'failures': 0})

        for c0, c1 in [('S', 'P4'), ('P4', 'P8'), ('S', 'P8')]:
            keys = sorted(set(data[n][c0]).intersection(data[n][c1]))
            assert len(keys) == len(data[n][c0]) == len(data[n][c1]), 'Missing paired blocks'
            a = np.array([data[n][c0][k] for k in keys])
            b = np.array([data[n][c1][k] for k in keys])
            d = a - b
            res = wilcoxon(d, alternative='greater', zero_method='wilcox', method='auto')
            nonzero = d[d != 0]
            # paired sign-based effect, in [-1,1]; complement w/ absolute ms effect
            paired_direction = float((np.sum(nonzero > 0) - np.sum(nonzero < 0)) / len(nonzero))
            lo, hi = bootstrap_paired_median_delta(d, seed=args.seed + n + len(c0) + len(c1))
            comparisons.append({'n_dependencies': n, 'comparison': f'{c0}->{c1}',
                'n_pairs': len(keys), 'paired_median_delta_ms': float(np.median(d)),
                'ci95_low_ms': lo, 'ci95_high_ms': hi, 'wilcoxon_p_one_sided': float(res.pvalue),
                'direction_effect': paired_direction,
                'reduction_of_group_medians_pct': 100 * (np.median(a) - np.median(b)) / np.median(a)})

    # Holm multiplicity correction by each size's 3 specified comparisons.
    for n in sizes:
        subset = [r for r in comparisons if r['n_dependencies'] == n]
        ordered = sorted(subset, key=lambda r: r['wilcoxon_p_one_sided'])
        last = 0.0
        for idx, r in enumerate(ordered):
            val = min(1.0, (len(ordered) - idx) * r['wilcoxon_p_one_sided'])
            last = max(last, val)
            r['holm_p'] = last

    write_csv(dest / 'summary.csv', summaries)
    write_csv(dest / 'comparisons.csv', comparisons)
    (dest / 'results.json').write_text(json.dumps({'summary': summaries,
        'comparisons': comparisons, 'quantile': 'numpy percentile linear interpolation',
        'paired_CI': '10000 bootstrap resamples of block-paired differences',
        'hypothesis_test': 'one-sided paired Wilcoxon, three comparisons per size with Holm adjustment'},
        ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('=== DESCRIPTIVE RESULTS (ms) ===')
    for r in summaries:
        print(f"n={r['n_dependencies']:2} {r['condition']:2}: median={r['median_ms']:.3f} p95={r['p95_ms']:.3f} p99={r['p99_ms']:.3f}")
    print('=== PAIRED COMPARISONS ===')
    for r in comparisons:
        print(f"n={r['n_dependencies']:2} {r['comparison']:6}: delta={r['paired_median_delta_ms']:.3f} ms, CI [{r['ci95_low_ms']:.3f}, {r['ci95_high_ms']:.3f}], p(Holm)={r['holm_p']:.4g}, directional={r['direction_effect']:.2f}")


def write_csv(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
