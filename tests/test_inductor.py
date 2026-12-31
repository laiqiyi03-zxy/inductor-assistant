"""3 个可运行测试案例 + 单元测试（标准库 unittest，零依赖）。

案例 1：方形螺旋基准算例——Mohan 电流片与修正 Wheeler 两式互校。
案例 2：圆形螺旋 + 参数扫描/Pareto。
案例 3：磁性薄膜粗估 + SVG/报告生成 + .eprj3 记录解析（合成样例，仅测解析器）。
"""
import math
import unittest

from inductor_assistant import DesignInput, estimate, pareto_front, scan
from inductor_assistant.eprj3 import parse_records
from inductor_assistant.geometry import spiral_svg
from inductor_assistant.report import markdown_report


class Case1SquareBaseline(unittest.TestCase):
    def test_two_formulas_agree(self):
        r = estimate(DesignInput())  # 方形 N=5, d=10mm, w=0.5, s=0.3, 1MHz
        self.assertAlmostEqual(r.inductance_h, 177.2e-9, delta=2e-9)
        rel = abs(r.inductance_wheeler_h - r.inductance_h) / r.inductance_h
        self.assertLess(rel, 0.05)  # 两式应高度一致
        self.assertGreater(r.r_ac_ohm, r.r_dc_ohm)
        self.assertGreater(r.q_factor, 0)

    def test_monotonic_in_turns(self):
        ls = [estimate(DesignInput(turns=n, outer_mm=20)).inductance_h
              for n in (2, 4, 6, 8)]
        self.assertEqual(ls, sorted(ls))

    def test_invalid_geometry_rejected(self):
        with self.assertRaises(ValueError):
            estimate(DesignInput(turns=20, outer_mm=5))


class Case2CircularAndScan(unittest.TestCase):
    def test_circular(self):
        r = estimate(DesignInput(shape="circular", turns=8, outer_mm=12,
                                 width_mm=0.4, spacing_mm=0.2, freq_hz=1e7))
        self.assertAlmostEqual(r.inductance_h, 432e-9, delta=10e-9)
        self.assertIsNone(r.inductance_wheeler_h)  # 圆形无 Wheeler 系数

    def test_scan_and_pareto(self):
        results = scan(1.0e-6, DesignInput(), tolerance=0.10)
        self.assertGreater(len(results), 0)
        for r in results:
            self.assertLessEqual(abs(r.inductance_h - 1e-6) / 1e-6, 0.10)
        front = pareto_front(results)
        self.assertGreater(len(front), 0)
        self.assertLessEqual(len(front), len(results))


class Case3FilmSvgReportEprj3(unittest.TestCase):
    def test_film_enhancement_and_saturation(self):
        r = estimate(DesignInput(film_mu_r=500, film_bs_t=1.0,
                                 film_thickness_um=2))
        self.assertGreater(r.inductance_film_h, r.inductance_h)
        self.assertIsNotNone(r.saturation_margin)
        self.assertTrue(any("粗估" in w for w in r.warnings))

    def test_svg_and_report(self):
        svg = spiral_svg(DesignInput())
        self.assertIn("<svg", svg)
        self.assertIn("d_out = 10 mm", svg)
        report = markdown_report(estimate(DesignInput()))
        self.assertIn("Mohan", report)
        self.assertIn("#嘉立创EDA AI生态热身赛", report)

    def test_eprj3_record_parser_synthetic(self):
        # 合成样例，仅验证解析器逻辑，不代表真实工程数据
        text = ('{"type":"DOCHEAD","id":"1"}||{"title":"demo"}|\n'
                '{"type":"COMPONENT","id":"2"}||{"partId":"R1"}|\n')
        records = parse_records(text)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[1]["body"]["partId"], "R1")


if __name__ == "__main__":
    unittest.main()
