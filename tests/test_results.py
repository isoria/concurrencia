"""Pure-stdlib consistency checks between the preserved 270 observations and IEEE tables."""
import csv
import statistics
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def percentile_linear(xs, percentile):
    xs = sorted(xs)
    f = (len(xs) - 1) * percentile / 100
    lo = int(f)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (f - lo)

class Results(unittest.TestCase):
    def test_csv_shape_and_reported_16(self):
        with (ROOT / 'data/measurements.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 270)
        self.assertTrue(all(r['response_valid'] == 'true' for r in rows))
        self.assertEqual(len({(r['block'],r['n_dependencies'],r['condition']) for r in rows}), 270)
        expected = {
            'S': (256.683,261.215,262.196),
            'P4':(68.998,70.694,71.050),
            'P8':(38.578,41.636,42.952)
        }
        for cond, stat_expected in expected.items():
            ms = [float(r['duration_ms']) for r in rows if r['condition']==cond and int(r['n_dependencies'])==16]
            self.assertEqual(len(ms), 30)
            got = [statistics.median(ms),percentile_linear(ms,95),percentile_linear(ms,99)]
            for result, target in zip(got,stat_expected):
                self.assertAlmostEqual(result,target,delta=.00051)

if __name__ == '__main__':
    unittest.main()
