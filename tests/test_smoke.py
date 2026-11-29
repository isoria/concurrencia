import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from benchmark import new_server, aggregate

class Smoke(unittest.TestCase):
    def test_all_strategies_and_integrity(self):
        s, t = new_server(1)
        try:
            url = 'http://127.0.0.1:%d' % s.server_address[1]
            for n in (4, 8, 16):
                for workers in (1, 4, 8):
                    ms, valid, returned = aggregate(url, n, workers)
                    self.assertTrue(valid)
                    self.assertEqual(returned, n)
                    self.assertGreater(ms, 0)
        finally:
            s.shutdown(); s.server_close(); t.join(timeout=3)

if __name__ == '__main__': unittest.main()
