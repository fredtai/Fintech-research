import io
import sys
import json
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch
import requests
import pandas as pd
from scripts.industry import classify
from scripts.planner import plan
from scripts.universe import SECURITIES

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp-server"))
import data_cache
import reported

with patch.object(data_cache, "Cache", return_value=data_cache.Cache(":memory:")):
    import server


def annual(symbol):
    return dict(
        ticker=symbol,
        source="Yahoo Finance",
        verification="single_source",
        currency="CNY" if "." in symbol else "USD",
        annual=[
            dict(
                period_end=f"{year}-12-31",
                operating_income=i,
                gross_profit=i + 2,
                capex=-5,
                revenue=100,
            )
            for i, year in enumerate([2023, 2024, 2025], 1)
        ],
    )


class Cohorts(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len({r["ticker"] for r in SECURITIES}), len(SECURITIES))
        for row in SECURITIES:
            self.assertEqual(classify(row), row["industry"])
            self.assertTrue(row["classification_source"].startswith("https://"))
            self.assertEqual(len(server.peer_universe(row["ticker"])["candidates"]), 3)
        pool = server.peer_universe("600036.SH", ["HK", "CN", "US"])
        ids = [r["issuer"] for r in pool["candidates"]]
        self.assertEqual(len(set(ids)), 7)
        self.assertNotIn("cmb", ids)
        self.assertIn("3968.HK", pool["duplicate_listings"])
        self.assertIn("error", server.peer_universe("AAPL"))
        self.assertIn("error", server.peer_universe("JPM", ["XX"]))

    @patch.object(server, "get_annual_financials", side_effect=annual)
    def test_single_fetch(self, fetch):
        series = server.benchmark_history(
            "TSLA", "operating_margin", [2025, 2024, 2023, 2024]
        )["series"]
        self.assertEqual(fetch.call_count, 4)
        self.assertEqual([r["median"] for r in series], [1, 2, 3])
        self.assertEqual([r["n"] for r in series], [3] * 3)
        sample = server.benchmark_history("002594.SZ", "capex_ratio", [2025])
        self.assertEqual(sample["series"][0]["target"], 5)
        self.assertEqual(sample["currency"], "CNY")

    def test_missing_data(self):
        def limited(s):
            result = annual(s)
            if s == "F":
                result["annual"][0]["revenue"] = 0
            if s == "GM":
                result["annual"].append(result["annual"][1])
            if s == "TSLA":
                result["annual"].pop()
            return result

        with patch.object(server, "get_annual_financials", side_effect=limited):
            result = server.benchmark_history(
                "TSLA", "operating_margin", [2023, 2024, 2025]
            )
            self.assertEqual(
                [r["status"] for r in result["series"]],
                ["insufficient_peers"] * 2 + ["missing_target"],
            )
            self.assertEqual(len(result["gaps"]), 3)
            self.assertNotIn("median", result["series"][0])
        for error in [
            dict(mock=True),
            dict(verification="mismatch"),
            dict(currency="EUR"),
            dict(ticker="XXX"),
        ]:
            with patch.object(
                server,
                "get_annual_financials",
                side_effect=lambda s: {**annual(s), **error},
            ):
                self.assertEqual(
                    len(server.benchmark_history("GM", "gross_margin", [2023])["gaps"]),
                    4,
                )
        for params in [
            ("JPM", "nim", [2025]),
            ("TSLA", "roe", [2025]),
            ("TSLA", "gross_margin", []),
        ]:
            self.assertIn("error", server.benchmark_history(*params))

    def test_history_route(self):
        p = plan("比较 TSLA 和同行历年营业利润率")
        self.assertIn("benchmark_history", p["tools"])
        self.assertNotIn(
            "benchmark_history", plan("比较 AAPL 和同行历年营业利润率")["tools"]
        )
        self.assertEqual(
            plan("微软和F 10-K 对比特斯拉和GM")["context"]["tickers"],
            ["MSFT", "F", "TSLA", "GM"],
        )

    def test_time_vs_peers(self):
        self.assertEqual(
            plan("对比微软2023和2024年毛利率")["context"]["intents"], ["earnings"]
        )
        self.assertEqual(
            plan("对比微软和苹果2024年毛利率")["context"]["intents"], ["peers"]
        )
        self.assertIn("cross_check_financials", plan("核对贵州茅台年报")["tools"])


class Statements(unittest.TestCase):
    def test_response_limits(self):
        for code, n in [(302, 1), (200, 6), (200, 2)]:
            r = requests.Response()
            r.status_code = code
            r.raw = io.BytesIO(b"x" * n)
            with patch.object(reported.requests, "get", return_value=r):
                if code == 200 and n <= 5:
                    self.assertEqual(reported.download("test", limit=5), b"xx")
                else:
                    with self.assertRaises(ValueError):
                        reported.download("test", limit=5)

    @patch.object(reported.yf, "Ticker")
    @patch.object(reported, "download")
    def test_cn(self, download, stock):
        def body(**changes):
            return json.dumps(
                {
                    "result": {
                        "data": [
                            dict(
                                {
                                    "SECURITY_CODE": "600519",
                                    "REPORT_DATE": "2024-12-31 00:00:00",
                                    "TOTAL_ASSETS": 120,
                                    "TOTAL_EQUITY": 45,
                                    "TOTAL_LIABILITIES": 75,
                                },
                                **changes,
                            )
                        ]
                    }
                }
            )

        download.return_value = body()
        day = pd.Timestamp("2024-12-31")
        frame = pd.DataFrame(
            {
                day: {
                    "Total Assets": 120,
                    "Total Equity Gross Minority Interest": 45,
                    "Stockholders Equity": 30,
                    "Total Liabilities Net Minority Interest": 75,
                }
            }
        )
        company = SimpleNamespace(
            info={"financialCurrency": "CNY"}, balance_sheet=frame
        )
        stock.return_value = company

        def verify():
            return server.cross_check_financials("600519.SH", "eastmoney", 2024)[
                "status"
            ]

        self.assertEqual(verify(), "matched")
        frame.loc["Total Assets", day] = 140
        self.assertEqual(verify(), "mismatch")
        frame.loc["Total Assets", day] = float("nan")
        self.assertEqual(verify(), "unavailable")
        for field in [dict(SECURITY_CODE="000001"), dict(REPORT_DATE="2023-12-31")]:
            download.return_value = body(**field)
            with self.assertRaises(ValueError):
                reported.eastmoney("600519.SS", 2024)
        download.return_value = body()
        company.info["financialCurrency"] = "USD"
        self.assertEqual(verify(), "unavailable")

    @patch.object(reported.yf, "Ticker")
    @patch.object(reported, "download", return_value=b"PDF")
    @patch.object(reported, "PdfReader")
    def test_apple(self, reader, download, stock):
        page = reader.return_value.pages[1]
        page.extract_text.return_value = """Apple Inc. CONDENSED CONSOLIDATED BALANCE SHEETS (Unaudited)
        (In millions, except number of shares, which are reflected in thousands, and par value)
        September 27, 2025 September 28, 2024 ASSETS:
        Total assets $ 359,241 $ 364,980 Total shareholders’ equity 73,733 56,950"""
        stock.return_value = SimpleNamespace(
            info={"financialCurrency": "USD"},
            balance_sheet=pd.DataFrame(
                {
                    pd.Timestamp("2025-09-30"): {
                        "Total Assets": 359241000000,
                        "Stockholders Equity": 73733000000,
                    }
                }
            ),
        )
        self.assertEqual(
            server.cross_check_financials("AAPL", "apple", 2025)["status"], "matched"
        )
        self.assertEqual(
            reported.apple(2024)["values"]["Stockholders Equity"], 56950000000
        )
        self.assertEqual(
            server.cross_check_financials("AAPL", "apple", 2024)["status"],
            "unavailable",
        )
        page.extract_text.return_value = page.extract_text.return_value.replace(
            "millions", "billions"
        )
        self.assertEqual(
            server.cross_check_financials("AAPL", "apple", 2025)["status"],
            "unavailable",
        )

    def test_unsupported(self):
        for params in [
            ("AAPL", "eastmoney", 2024),
            ("MSFT", "apple", 2025),
            ("AAPL", "sec", 2024),
            ("AAPL", "apple", None),
        ]:
            self.assertEqual(
                server.cross_check_financials(*params)["status"], "unavailable"
            )
