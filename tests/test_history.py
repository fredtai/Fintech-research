import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.planner import plan
from scripts.evidence import walk_forward
from scripts.industry import sector_value

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp-server"))
import data_cache
import reported

with patch.object(data_cache, "Cache", return_value=data_cache.Cache(":memory:")):
    import server


class History(unittest.TestCase):
    def test_versions(self):
        data = dict(
            ticker="MSFT",
            verification="single_source",
            source="Yahoo Finance",
            currency="USD",
            annual=[dict(period_end="2025-06-30", revenue=1)],
        )
        with (
            tempfile.TemporaryDirectory() as root,
            patch.object(server, "DIR", root),
            patch.object(server, "get_annual_financials", return_value=data),
        ):
            read = server.statement_versions
            self.assertEqual(read("MSFT")["versions"], [])
            self.assertIn("error", read("?"))
            for _ in range(2):
                self.assertEqual(len(read("msft", True)["versions"]), 1)
            data["annual"][0]["revenue"] = 2
            self.assertEqual(read("MSFT", True)["versions"][0]["changed"], ["revenue"])
            data["annual"][0]["revenue"] = 3
            data["annual"] *= 2
            self.assertIn("error", read("MSFT", True))
            self.assertEqual(len(read("MSFT")["versions"]), 2)
            self.assertIn("error", read("AAPL", True))

    @patch.object(reported, "download")
    def test_msft(self, download):
        rows = [
            "(In millions)",
            "June 30, 2025 2024",
            "Assets",
            "Total assets $ 619,003 $ 512,163",
            "Total stockholders’ equity 343,479 268,477",
        ]
        download.return_value = (
            "<table>"
            + "".join("<tr><td>" + x + "</td></tr>" for x in rows)
            + "</table>"
        ).encode()
        self.assertEqual(
            reported.microsoft(2024)["values"]["Total Assets"], 512163000000
        )
        self.assertEqual(
            reported.microsoft(2025)["values"]["Stockholders Equity"], 343479000000
        )
        download.return_value = download.return_value.replace(b"millions", b"thousands")
        self.assertEqual(
            server.cross_check_financials("MSFT", "microsoft", 2025)["status"],
            "unavailable",
        )

    def test_forecast(self):
        inputs = dict(
            model="ddm", cost_of_equity=0.1, dividend_per_share=1, growth=0.02
        )
        with self.assertRaises(ValueError):
            sector_value("bank", dict(inputs, model="unknown"))
        for industry in ("bank", "insurance"):
            self.assertAlmostEqual(sector_value(industry, inputs)["per_share"], 12.75)
        with self.assertRaises(ValueError):
            sector_value("auto", inputs)
        with self.assertRaises(ValueError):
            sector_value("bank", dict(inputs, growth=0.1))
        row = dict(
            ticker="EX",
            currency="USD",
            inputs=inputs,
            as_of="2023-04-01",
            available_on="2023-03-31",
            outcome_date="2024-04-01",
            actual_price=10,
            source="example",
            price_source="example",
        )
        score = server.valuation_backtest
        self.assertAlmostEqual(score("bank", [row])["mape"], 27.5)
        for bad in [
            [],
            [row, row],
            [dict(row, available_on="2023-04-02")],
            [dict(row, mock=True)],
            [
                row,
                dict(
                    row,
                    ticker="ZZ",
                    inputs=dict(
                        book_per_share=8, roe=0.12, cost_of_equity=0.1, growth=0.02
                    ),
                ),
            ],
        ]:
            self.assertIn("error", score("bank", bad))
        series = [
            dict(status="ok", year=2022, target=4, median=9),
            dict(status="ok", year=2023, target=5, median=2),
        ]
        self.assertEqual(walk_forward(series)["mae_pp"], 4)
        self.assertEqual(walk_forward(series)["baseline_mae_pp"], 1)
        series[1]["year"] = 2024
        self.assertIsNone(walk_forward(series)["mae_pp"])

    def test_dialog(self):
        first = plan("比较苹果和微软2024年毛利率")["context"]
        more = plan("再加上英伟达", first)["context"]
        self.assertEqual(more["tickers"], ["AAPL", "MSFT", "NVDA"])
        self.assertIn("which_issuer", plan("后者的财报", more)["clarify"])
        second = plan("再看后者的现金流呢", first)["context"]
        self.assertEqual(second["tickers"], ["MSFT"])
        self.assertEqual(second["periods"], ["2024年"])
        third = plan("改成2023年", second)["context"]
        self.assertEqual(third["intents"], ["cash"])
        self.assertEqual(third["periods"], ["2023年"])
        self.assertIn("statement_versions", plan("看微软历次修订")["tools"])
        self.assertIn("valuation_backtest", plan("招行股息折现估值回测")["tools"])
        p = plan("核对苹果财报和现金流，再估值")
        self.assertEqual(p["stages"], [["earnings"], ["verify"], ["cash"], ["value"]])
