import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from jfet_model import shockley_id, transfer_curve  # noqa: E402


class TransferCurveTests(unittest.TestCase):
    def test_shockley_key_points(self):
        self.assertAlmostEqual(shockley_id(8.0, -4.0, 0.0).id_ma, 8.0)
        self.assertAlmostEqual(shockley_id(8.0, -4.0, -2.0).id_ma, 2.0)
        p_cut = shockley_id(8.0, -4.0, -4.0)
        self.assertAlmostEqual(p_cut.id_ma, 0.0)
        self.assertEqual(p_cut.status, "CUTOFF")

    def test_default_transfer_curve_from_vp_to_zero(self):
        points = transfer_curve(8.0, -4.0, steps=4)
        self.assertEqual(len(points), 5)
        self.assertAlmostEqual(points[0].vgs_v, -4.0)
        self.assertAlmostEqual(points[0].id_ma, 0.0)
        self.assertAlmostEqual(points[2].vgs_v, -2.0)
        self.assertAlmostEqual(points[2].id_ma, 2.0)
        self.assertAlmostEqual(points[-1].vgs_v, 0.0)
        self.assertAlmostEqual(points[-1].id_ma, 8.0)

    def test_custom_vgs_range_includes_cutoff_region(self):
        points = transfer_curve(8.0, -4.0, vgs_min_v=-6.0, vgs_max_v=-1.0, steps=5)
        self.assertEqual(len(points), 6)
        self.assertAlmostEqual(points[0].vgs_v, -6.0)
        self.assertAlmostEqual(points[0].id_ma, 0.0)
        self.assertEqual(points[0].status, "CUTOFF")
        self.assertAlmostEqual(points[-1].vgs_v, -1.0)
        self.assertAlmostEqual(points[-1].id_ma, 4.5)
        self.assertEqual(points[-1].status, "VALID")

    def test_rejects_invalid_vgs_range_and_params(self):
        with self.assertRaises(ValueError):
            transfer_curve(8.0, -4.0, vgs_min_v=-2.0, vgs_max_v=0.5)
        with self.assertRaises(ValueError):
            transfer_curve(8.0, -4.0, vgs_min_v=-1.0, vgs_max_v=-2.0)
        with self.assertRaises(ValueError):
            transfer_curve(8.0, 4.0)
        with self.assertRaises(ValueError):
            transfer_curve(0.0, -4.0)


if __name__ == "__main__":
    unittest.main()
