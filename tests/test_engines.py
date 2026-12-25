import io
import json
import re
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from scripts import forensic, valuation

ROOT = Path(__file__).resolve().parents[1]


class Engines(unittest.TestCase):
    def test_dcf_perpetuity(self):
        result = valuation.dcf_value({"fcf": [10]}, 0.1, 0, 2, 20)
        self.assertAlmostEqual(result["per_share"], 40)
        self.assertAlmostEqual(valuation.epv_value(10, 0.1, net_debt=20)["equity"], 80)

    def test_invalid_dcf(self):
        for wacc, shares in [(0.03, 1), (0.02, 1), (0.1, 0)]:
            with self.assertRaises(ValueError):
                valuation.dcf_value({"fcf": [10]}, wacc, 0.03, shares, 0)

    def test_full_valuation(self):
        with redirect_stdout(io.StringIO()) as out:
            results = valuation.run(valuation.DEMO)
        self.assertLess(results["bear"]["per_share"], results["base"]["per_share"])
        self.assertLess(results["base"]["per_share"], results["bull"]["per_share"])
        self.assertIn("57.5/share", out.getvalue())
        self.assertIn("Monte Carlo", out.getvalue())

    def test_invalid_weights_never_produce_recommendations(self):
        for weights in [(0.2, 0.4), (-0.1, 1.1), (float("nan"), 1)]:
            scenarios = [
                {"name": str(i), "prob": p, "fcf": [1]} for i, p in enumerate(weights)
            ]
            with redirect_stdout(io.StringIO()) as out, self.assertRaises(ValueError):
                valuation.run(
                    dict(valuation.DEMO, scenarios=scenarios, sensitivity=None)
                )
            self.assertNotIn("Position Sizing", out.getvalue())

    def test_unweighted_scenario(self):
        with redirect_stdout(io.StringIO()) as out:
            valuation.run(
                dict(
                    shares=1,
                    wacc=0.1,
                    terminal_g=0,
                    price=5,
                    scenarios=[{"name": "base", "fcf": [1]}],
                )
            )
        self.assertNotIn("PLAIN-LANGUAGE SUMMARY", out.getvalue())

    def test_forensics(self):
        for data, grade in [
            (forensic.DEMO_HEALTHY, "A"),
            (forensic.DEMO_MANIPULATIVE, "D"),
        ]:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(forensic.generate_report(data)["grade"], grade)
        self.assertAlmostEqual(forensic.altman_z_score(forensic.DEMO_HEALTHY), 4.186)
        self.assertAlmostEqual(
            forensic.beneish_m_score(forensic.DEMO_HEALTHY), -2.22947
        )

    def test_zero_cash_flow(self):
        with redirect_stdout(io.StringIO()) as out:
            forensic.generate_report(dict(forensic.DEMO_HEALTHY, cfo=0))
        self.assertIn("QUALITY: LOW", out.getvalue())


class Repository(unittest.TestCase):
    def test_routes(self):
        routes = (ROOT / "SKILL.md").read_text().split("**Routing rules:**")[0]
        commands = re.findall(r"`/([a-z]+)`", routes)
        self.assertTrue(
            {"probe", "dive", "track", "value", "landscape"} <= set(commands)
        )
        paths = re.findall(r"`((?:skills|commands|scripts)/[\w./-]+)`", routes)
        for path in paths + [f"commands/{cmd}.md" for cmd in commands]:
            self.assertTrue((ROOT / path).is_file(), path)

    def test_json(self):
        def unique(pairs):
            self.assertEqual(len(pairs), len(dict(pairs)), path)
            return dict(pairs)

        for path in [
            ROOT / ".mcp.json",
            *ROOT.glob("docs/**/*.json"),
            *ROOT.glob("mcp-server/**/*.json"),
        ]:
            json.loads(path.read_text(), object_pairs_hook=unique)


class ModelLimits(unittest.TestCase):
    def test_recovery_vs_unsustainable_terminal(self):
        value = valuation.dcf_value({"fcf": [-10, 20]}, 0.1, 0.02, 1, 0)
        self.assertGreater(value["ev"], 0)
        for sc in [
            {"fcf": [-1, 0]},
            {"fcf": [-1, -3]},
            {"fcf": [float("nan")]},
            {"fcf": [1], "annual_dilution": -1},
            {"fcf": [1], "fade_years": -1},
            {"revenue": [], "fcf_margin": []},
        ]:
            with self.assertRaises(ValueError):
                valuation.dcf_value(sc, 0.1, 0.02, 1, 0)

    def test_extreme_reverse_dcf(self):
        for interim in [[], [150, 150], [float("inf")]]:
            with self.assertRaises(ValueError):
                valuation.reverse_dcf(10, 1, 0, 0.1, 0.02, interim, [0.2], 1)

    def test_monte_carlo_guards(self):
        for invalid in [
            dict(n=0),
            dict(years=0),
            dict(growth_std=-1),
            dict(margin_high=0.01),
            dict(wacc_low=0.01),
        ]:
            with self.assertRaises(ValueError):
                valuation.run_montecarlo(
                    dict(valuation.DEMO["montecarlo"], **invalid), valuation.DEMO
                )

    def test_loss_making_company(self):
        for income in [-10, 0]:
            with redirect_stdout(io.StringIO()) as out:
                report = forensic.generate_report(
                    dict(forensic.DEMO_HEALTHY, net_income=income, cfo=-20)
                )
            self.assertEqual(report["signal"], "REVIEW")
            self.assertIsNone(report["grade"])
            self.assertNotIn("QUALITY: HIGH", out.getvalue())
            with self.assertRaises(ValueError):
                valuation.epv_value(income, 0.09)
        with self.assertRaises(ValueError):
            valuation.run_eva(dict(valuation.DEMO["eva"], nopat=-2), valuation.DEMO)
        with self.assertRaises(ValueError):
            valuation.run_pvgo({"earnings_ps": -1}, valuation.DEMO)

    def test_sector_applicability(self):
        for sector in ["bank", "insurance", "REIT", "technology"]:
            with redirect_stdout(io.StringIO()):
                result = forensic.generate_report(
                    dict(forensic.DEMO_HEALTHY, industry=sector)
                )
            self.assertIsNone(result["grade"])
        for sector in ["bank", "insurance"]:
            with self.assertRaises(ValueError):
                valuation.run(dict(valuation.DEMO, industry=sector))
        self.assertEqual(valuation.epv_value(5, 0.1, "NI")["equity"], 50)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(
                forensic.generate_report(
                    dict(forensic.DEMO_HEALTHY, industry="manufacturing")
                )["grade"],
                "A",
            )

    def test_no_mock_or_nonfinite_inputs(self):
        for obj in [dict(mock=True), dict(cfo=float("inf"))]:
            with redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                forensic.generate_report(dict(forensic.DEMO_HEALTHY, **obj))
        for obj in [dict(mock=True), dict(price=0), dict(price=float("nan"))]:
            with self.assertRaises(ValueError):
                valuation.run(dict(valuation.DEMO, **obj))

    def test_no_automated_position_for_negative_equity(self):
        with redirect_stdout(io.StringIO()) as out:
            valuation.run(dict(valuation.DEMO, net_debt=200))
        self.assertNotIn("Position Sizing", out.getvalue())
        self.assertIn("withheld", out.getvalue())

    def test_price_sensitivity_and_calibration(self):
        for price in (10, 54, 57, 64, 70):
            with redirect_stdout(io.StringIO()) as report:
                valuation.run(
                    dict(valuation.DEMO, price=price, montecarlo=None, reverse=None)
                )
            self.assertIn("PLAIN-LANGUAGE SUMMARY", report.getvalue())
        self.assertEqual(valuation.calibrate(150, 40, 70), "Significantly Overvalued")
        self.assertEqual(valuation.calibrate(10, 40, 70), "Significantly Undervalued")

    def test_risk_bands(self):
        self.assertEqual(forensic.interpret_z_score(2.5)["zone"], "GREY")
        self.assertEqual(forensic.interpret_m_score(-2)["risk"], "MEDIUM")
        self.assertEqual(forensic.earnings_quality(130, 100)[1]["quality"], "HIGH")
        for data, expected in [
            (dict(x4=0, x5=0.8, dsri=1.21), "C"),
            (dict(dsri=1.21), "B"),
        ]:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    forensic.generate_report(dict(forensic.DEMO_HEALTHY, **data))[
                        "grade"
                    ],
                    expected,
                )
