import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


VALID_DATA = {
    "idss": "8",
    "vp": "-4",
    "vdd": "15",
    "rd": "2",
    "rs": "1",
}


class WebAppTests(unittest.TestCase):
    def setUp(self):
        from webapp import create_app

        self.app = create_app()
        self.client = self.app.test_client()

    def test_get_form_shows_all_input_fields_with_units(self):
        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        for name in ("idss", "vp", "vdd", "rd", "rs"):
            self.assertIn(f'name="{name}"', html)
        self.assertIn("mA", html)
        self.assertIn("kΩ", html)
        self.assertIn("V", html)

    def test_valid_form_returns_qpoint_with_units_and_status(self):
        response = self.client.post("/", data=VALID_DATA)
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("2.0000 mA", html)
        self.assertIn("-2.0000 V", html)
        self.assertIn("9.0000 V", html)
        self.assertIn("VALID_SATURATION", html)
        self.assertIn("/plot?", html)
        self.assertIn("rs=1", html)
        self.assertIn("transfer", html.lower())

    def test_invalid_vp_names_field_and_does_not_report_success(self):
        data = dict(VALID_DATA, vp="4")
        response = self.client.post("/", data=data)
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("VP", html)
        self.assertIn("N-channel", html)
        self.assertNotIn("VALID_SATURATION", html)

    def test_low_vdd_shows_warning_instead_of_success(self):
        data = dict(VALID_DATA, vdd="6")
        response = self.client.post("/", data=data)
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("MODEL_NOT_APPLICABLE", html)
        self.assertIn("Warning", html)
        self.assertNotIn("VALID_SATURATION", html)

    def test_plot_endpoint_returns_png(self):
        response = self.client.get(
            "/plot?idss=8&vp=-4&rs=1&vgsq=-2&idq=2"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "image/png")
        self.assertEqual(response.data[:8], b"\x89PNG\r\n\x1a\n")

    def test_plot_endpoint_rejects_nonpositive_rs(self):
        response = self.client.get(
            "/plot?idss=8&vp=-4&rs=0&vgsq=-2&idq=2"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("RS", response.get_data(as_text=True))

    def test_custom_vgs_range_renders_samples_and_rejects_positive_vgs_max(self):
        ok_resp = self.client.post(
            "/",
            data=dict(VALID_DATA, vgs_min="-6", vgs_max="-1"),
        )
        ok_html = ok_resp.get_data(as_text=True)
        self.assertEqual(ok_resp.status_code, 200)
        self.assertIn("Transfer Curve Samples (-6.00 V to -1.00 V)", ok_html)
        self.assertIn("vgs_min=-6.0", ok_html)
        self.assertIn("vgs_max=-1.0", ok_html)

        bad_resp = self.client.post(
            "/",
            data=dict(VALID_DATA, vgs_min="-4", vgs_max="0.5"),
        )
        bad_html = bad_resp.get_data(as_text=True)
        self.assertEqual(bad_resp.status_code, 200)
        self.assertIn("VGS max", bad_html)
        self.assertNotIn("VALID_SATURATION", bad_html)

    def test_plot_endpoint_accepts_custom_vgs_range(self):
        response = self.client.get(
            "/plot?idss=8&vp=-4&rs=1&vgsq=-2&idq=2&vgs_min=-6&vgs_max=-1"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "image/png")
        self.assertEqual(response.data[:8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
