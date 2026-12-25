import tempfile
import unittest
import sys
from pathlib import Path
from unittest.mock import Mock, patch
from scripts.evidence import versions
from scripts.workflow import verify

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp-server"))
import data_cache

with patch.object(data_cache, "Cache", return_value=data_cache.Cache(":memory:")):
    import server


def control():
    return dict(
        status="matched",
        ticker="MSFT",
        period="2025-06-30",
        provider_period="2025-06-30",
        currency="USD",
        fields={
            k: {"matches": True, "yahoo": 123}
            for k in ("Total Assets", "Stockholders Equity")
        },
    )


class Workflow(unittest.TestCase):
    def test_retry_and_stop(self):
        check = Mock(side_effect=[TimeoutError(), dict(error="403"), control()])
        r = verify("MSFT", 2025, check)
        self.assertEqual(
            [v["source"] for v in r["attempts"]], ["sec", "sec", "microsoft"]
        )
        self.assertEqual(sum(r["components"].values()), r["score"])
        for invalid in ({"mock": True}, {"status": "mismatch"}):
            check = Mock(return_value=invalid)
            self.assertEqual(verify("MSFT", 2025, check)["score"], 0)
            check.assert_called_once()
        for bad in [
            dict(control(), period="2023-06-30"),
            dict(control(), fields={}),
            dict(control(), ticker="AAPL"),
        ]:
            self.assertIsNone(verify("MSFT", 2025, Mock(return_value=bad))["score"])

    @patch.object(server, "get_annual_financials")
    @patch.object(server, "cross_check_financials")
    def test_accept(self, check, fetch):
        check.side_effect = lambda t, s, y: (
            control() if s == "microsoft" else {"error": "403"}
        )
        annual = dict(assets=123, revenue=5, cfo=12, period_end="2025-06-30")
        fetch.return_value = dict(
            ticker="MSFT",
            currency="USD",
            annual=[annual],
            source="Yahoo Finance",
            verification="single_source",
        )

        def run():
            return server.run_research("核对微软2025年财报", 2025)

        self.assertTrue(run()["complete"])
        annual["assets"] = 8
        self.assertEqual(run()["steps"]["verify"]["score"], 0)
        fetch.return_value["mock"] = True
        self.assertEqual(run()["steps"]["verify"]["status"], "blocked")

    def test_routing(self):
        run = server.run_research
        self.assertIn("error", run("苹果和微软", 2025))
        self.assertIn("error", run("微软2024年财报", 2025))
        self.assertEqual(run("微软同行", 2025)["steps"]["peers"]["status"], "review")
        self.assertFalse(run("苹果同行", 2025)["complete"])
        self.assertFalse(run("苹果新闻", 2025)["complete"])
        args = dict(dividend_per_share=1, cost_of_equity=0.1, growth=0.02)
        self.assertAlmostEqual(
            run("招行股利折现", 2025, args)["steps"]["value"]["per_share"], 12.75
        )
        self.assertIn(
            "error", run("招行股利折现", 2025, dict(args, model="justified_pb"))
        )
        self.assertIn("error", run("招行股利折现和DCF", 2025, args))
        self.assertIn("error", run("招行制药股估值", 2025, args))

    def test_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "observations.db"
            row = dict(period_end="2024-12-31", assets=5)
            report = dict(
                annual=[row],
                verification="single_source",
                ticker="F",
                source="Yahoo Finance",
                currency="USD",
            )
            cutoff = versions(db, "F", report)["versions"][0]["observed"]
            row["assets"] = 7
            versions(db, "F", report)
            self.assertEqual(
                versions(db, "F", as_of=cutoff)["versions"][0]["values"]["assets"], 5
            )
            self.assertFalse(
                versions(db, "F", as_of="2023-01-01T00:00:00Z")["versions"]
            )
            with self.assertRaises(ValueError):
                versions(db, "F", as_of="2025")
            self.assertIn("error", server.statement_versions("F", True, cutoff))

    def test_matched_backtests(self):
        row = dict(
            ticker="EX",
            as_of="2024-06-01",
            available_on="2024-05-01",
            outcome_date="2025-06-01",
            actual_price=13,
            source="example",
            price_source="example",
            currency="USD",
            models=dict(
                ddm=dict(growth=0.02, cost_of_equity=0.1, dividend_per_share=1),
                justified_pb=dict(
                    roe=0.1, growth=0.02, cost_of_equity=0.1, book_per_share=10
                ),
            ),
        )
        self.assertEqual(
            server.compare_valuations("bank", [row])["lower_sample_mape"], "ddm"
        )
        self.assertIn("error", server.compare_valuations("auto", [row]))
        self.assertIn(
            "error",
            server.compare_valuations("bank", [dict(row, available_on="2025-01-01")]),
        )
