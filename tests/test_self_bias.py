import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from self_bias import self_bias_id  # noqa: E402


class SelfBiasLineTests(unittest.TestCase):
    def test_self_bias_line_passes_through_qpoint(self):
        # J4 solution: VGSQ = -2 V, IDQ = 2 mA with RS = 1 kOhm.
        self.assertAlmostEqual(self_bias_id(-2.0, 1.0), 2.0)

    def test_self_bias_line_rejects_nonpositive_rs(self):
        with self.assertRaises(ValueError):
            self_bias_id(-2.0, 0.0)


if __name__ == "__main__":
    unittest.main()
