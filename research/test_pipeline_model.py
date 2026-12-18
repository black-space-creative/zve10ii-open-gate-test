"""Tests of the model only; no upstream programs, camera or firmware are run."""
import unittest
from pathlib import Path
from pipeline_model import Size, build_report

ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build_report(ROOT)
        cls.modes = {m["name"]: m for m in cls.report["modes"]}

    def test_source_raw_buffer_arithmetic(self):
        b = self.report["raw_buffer_source"]
        self.assertEqual(b["research_unit_bytes"], 6016 * 3980)
        self.assertEqual(b["default_stage_row_margin_bytes"], 4 * 6016)
        self.assertEqual(b["alternate_stage_row_margin_bytes"], 96 * 6016)

    def test_4k_exact_geometry_and_small_vertical_enlargement(self):
        m = self.modes["4K OG default"]
        self.assertEqual(m["relative_vertical_stretch_if_full_window_fills_file"], 0)
        self.assertGreater(m["front_to_file_scale_y"], 1)
        self.assertEqual(m["geometric_sampling_ceiling"], {"width": 3840, "height": 2438})

    def test_alt_geometry_distortion(self):
        m = self.modes["4K OG alternate"]
        self.assertAlmostEqual(m["relative_vertical_stretch_if_full_window_fills_file"], 0.02373581, places=5)

    def test_upscaled_5k_is_not_a_native_5k_path(self):
        m = self.modes["5.76K file with existing front end"]
        self.assertFalse(m["at_least_5120_wide_sampling_path"])
        self.assertFalse(m["no_output_axis_upscale"])
        self.assertEqual(m["geometric_sampling_ceiling"], {"width": 4336, "height": 2438})

    def test_hypothetical_5k_path_and_rate(self):
        m = self.modes["5.184K 3:2"]
        self.assertTrue(m["no_output_axis_upscale"])
        self.assertTrue(m["at_least_5120_wide_sampling_path"])
        self.assertIn("hypothesis", m["status"])
        self.assertAlmostEqual(m["encoded_megapixels_per_second"], 429.552, delta=0.2)

    def test_stock_rate_is_not_capacity_proof(self):
        m = self.modes["Stock UHD 59.94p output-rate reference"]
        self.assertIn("reference", m["name"])
        self.assertIn("assumed", m["status"])
        self.assertLess(self.modes["5.184K 3:2"]["encoded_megapixels_per_second"],
                        m["encoded_megapixels_per_second"])
        self.assertIn("not optical measurement", self.report["scope"])

    def test_invalid_dimensions(self):
        for pair in [(0, 4), (4, -1), (True, 1), (4.0, 2)]:
            with self.assertRaises(ValueError):
                Size(*pair)


if __name__ == "__main__":
    unittest.main()
