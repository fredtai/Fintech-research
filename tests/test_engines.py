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
