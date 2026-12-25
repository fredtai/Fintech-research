import re
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts.industry import benchmark, classify, sector_value, ratio, METRICS, SECTORS
from scripts.planner import plan, INDEX, RULES, TAGS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mcp-server"))
import supplements
import data_cache

with patch.object(data_cache, "Cache", return_value=data_cache.Cache(":memory:")):
    import server


class Routing(unittest.TestCase):
    def test_configuration(self):
        self.assertEqual(len(INDEX), len(TAGS))
        for key, spec in RULES.items():
            self.assertTrue((ROOT / spec["skill"]).is_file())
            self.assertTrue((ROOT / "commands" / (spec["command"] + ".md")).is_file())
            self.assertLessEqual(set(spec["after"]), set(RULES))
            self.assertIn(key, plan(spec["terms"][0])["context"]["intents"])
            for tool in spec["tools"]:
                self.assertTrue(callable(getattr(server, tool)))
        full = plan("，".join(rule["terms"][0] for rule in RULES.values()) + ", 估值")
        self.assertEqual(len(full["tasks"]), len(RULES))
        for i, t in enumerate(full["tasks"]):
            self.assertLessEqual(set(t["after"]), set(full["context"]["intents"][:i]))

    def test_documented_examples(self):
        for path in ROOT.glob("README*.md"):
            query = re.search('scripts.planner "(.*)"', path.read_text())[1]
            slots = plan(query)["context"]
            self.assertTrue(
                {"verify", "peers", "value", "thesis"} <= set(slots["intents"]), path
            )
            self.assertEqual(slots["industries"], ["bank"])
            self.assertEqual(slots["models"], ["justified_pb"])
        for path in [*ROOT.glob("README*.md"), *(ROOT / "docs").rglob("*.md")]:
            for link in re.findall(r"]\(([^)# ]+)", path.read_text()):
                if not link.startswith("http"):
                    self.assertTrue((path.parent / link).exists(), (path, link))

    def test_compound_order(self):
        p = server.plan_research(
            "跟踪 JPM、0939.HK 和 600036.SH，估值前比较净息差与不良率，先核对财报"
        )
        ctx = p["context"]
        self.assertEqual(ctx["tickers"], ["JPM", "0939.HK", "600036.SS"])
        self.assertEqual(ctx["metrics"], ["nim", "npl"])
        self.assertEqual(ctx["industries"], ["bank"])
        self.assertEqual(
            ctx["intents"], ["earnings", "verify", "peers", "value", "watch"]
        )
        self.assertIn("get_hkex_disclosures", p["tools"])
        self.assertIn("issuer_report", p["tools"])
        self.assertEqual(p["tools"].count("get_annual_financials"), 1)

    def test_longest_match_negation_and_context(self):
        p = plan("腾讯2025Q1财报前瞻，不做估值")
        self.assertEqual(p["context"]["intents"], ["preview"])
        self.assertIn("value", p["excluded"])
        second = plan("再看它的现金流，做反向DCF", p["context"])
        self.assertEqual(second["context"]["tickers"], ["0700.HK"])
        self.assertEqual(second["context"]["periods"], ["2025Q1"])
        self.assertEqual(second["context"]["models"], ["reverse_dcf"])
        self.assertEqual(second["context"]["intents"], ["cash", "value"])
        self.assertEqual(
            plan("换成微软做同样的", second["context"])["context"]["tickers"], ["MSFT"]
        )
        self.assertEqual(plan("NVDA 估值", p["context"])["context"]["periods"], [])
        self.assertEqual(
            plan("monitor AAPL earnings and verify cash flow before DCF")["context"][
                "intents"
            ],
            ["earnings", "verify", "cash", "value", "watch"],
        )

    def test_ambiguity_and_model(self):
        self.assertEqual(plan("看看小米")["clarify"], ["research_goal"])
        self.assertIn("ticker", plan("做DCF估值")["clarify"])
        self.assertEqual(
            plan("0700.hk 财报前瞻和财报解读")["clarify"], ["pre_or_post_earnings"]
        )
        self.assertIn("industry_valuation", plan("JPM的合理市净率")["tools"])
        self.assertNotIn("dcf", plan("AAPL valuation without DCF")["context"]["models"])
        self.assertEqual(plan("分析苹果的护城河")["context"]["intents"], ["business"])
        for args in [("",), ("x" * 3001,), ("AAPL", {"tickers": "AAPL"})]:
            self.assertIn("error", server.plan_research(*args))

    def test_financial_tokens_and_compound_followup(self):
        p = plan("Compare F and GM 10-K, EV/EBITDA, CFO/NI, R&D and P/AFFO")
        self.assertEqual(p["context"]["tickers"], ["F", "GM"])
        first = plan("JPM 2025年核对财报、净息差与估值")
        second = plan("换成 0939.HK 做同样的", first["context"])
        for key in ["periods", "metrics", "intents"]:
            self.assertEqual(second["context"][key], first["context"][key])
        self.assertIn("get_hkex_disclosures", second["tools"])

    def test_repeat_and_suppress(self):
        p = plan("分析银行NIM和ROE")
        self.assertEqual(
            plan("继续同样的", p["context"])["context"]["metrics"], ["nim", "roe"]
        )
        self.assertNotIn(
            "peers", plan("AAPL 观察现金流，不做同行对比")["context"]["intents"]
        )
        self.assertEqual(plan("研究苹果")["context"]["intents"], ["business"])
        self.assertEqual(plan("核对财报")["clarify"], ["ticker"])


def bank(name, profit, market="US"):
    code = {"US": ("SIC", "6021"), "HK": ("HSICS", "銀行"), "CN": ("CSRC2012", "J66")}[
        market
    ]
    return dict(
        ticker=name,
        issuer=name,
        market=market,
        standard=code[0],
        code=code[1],
        industry="bank",
        classification_source="fixture",
        source="fixture",
        currency={"US": "USD", "HK": "HKD", "CN": "CNY"}[market],
        accounting="IFRS" if market == "HK" else "CAS" if market == "CN" else "US GAAP",
        aligned_basis="comparable-NII",
        adjustment_note="fixture: identical net interest scope",
        basis="FY",
        period_end="2025-12-31",
        values={"net_interest_income": profit, "avg_earning_assets": 100},
    )


class SectorModels(unittest.TestCase):
    def test_cross_market_quartiles(self):
        peers = [bank("B", 1, "HK"), bank("C", 2, "CN"), bank("D", 3)]
        r = server.industry_benchmark(bank("A", 2), peers, ["nim"])["metrics"]["nim"]
        self.assertEqual(
            (r["q1"], r["median"], r["q3"], r["percentile"]), (1.5, 2, 2.5, 50)
        )
        self.assertEqual(
            classify(dict(bank("E", 2), standard="GICS", code="40101010")), "bank"
        )

    def test_exclusions(self):
        excluded = [
            dict(bank("B", 1, "CN"), adjustment_note=None),
            bank("A", 2),
            dict(bank("D", 1), basis="TTM"),
            dict(bank("D", 1), period_end="2024-12-31"),
            dict(bank("S", 1), industry="software", code="7372"),
            dict(bank("K", 1), mock=True),
            {},
            dict(bank("Z", 2), classification_source=None),
        ]
        data = benchmark(bank("A", 1), excluded + [bank("C", 2), bank("C", 2)], ["nim"])
        self.assertEqual(len(data["excluded"]), 9)
        self.assertEqual(data["metrics"]["nim"]["status"], "insufficient_peers")
        self.assertNotIn("median", data["metrics"]["nim"])

    def test_local_code_and_multiple_dates(self):
        self.assertEqual(
            server.resolve_industry("HK", "HSICS", "銀行")["industry"], "bank"
        )
        self.assertIn("error", server.resolve_industry("HK", "SIC", "6021"))
        rows = [
            dict(
                bank(key, 5),
                price_date="2025-12-31",
                values={"market_cap": 12, "equity": 10},
            )
            for key in "ABCD"
        ]

        def compare():
            return benchmark(rows[0], rows[1:], ["pb"])["metrics"]["pb"]

        self.assertAlmostEqual(compare()["median"], 1.2)
        rows[1]["price_date"] = "2025-12-30"
        self.assertEqual(compare()["n"], 2)
        rows[0].pop("price_date")
        self.assertIsNone(compare()["target"])
        rows[0]["segment"] = "regional"
        self.assertEqual(compare()["n"], 0)

    def test_bad_codes_and_inputs(self):
        for kwargs in [
            dict(standard="other"),
            dict(code="NO"),
            dict(industry="software"),
            dict(basis="Q1"),
        ]:
            self.assertIn(
                "error", server.industry_benchmark(dict(bank("A", 0), **kwargs), [])
            )
        self.assertIn(
            "error", server.industry_benchmark(bank("A", 1), [], ["loss_ratio"])
        )
        self.assertIn("error", server.industry_benchmark({}, [{}] * 201))
        self.assertIsNone(ratio({"net_income": 1, "avg_equity": 0}, "roe"))
        self.assertIsNone(ratio({"net_income": float("nan"), "avg_equity": 1}, "roe"))

    def test_all_metrics_and_models(self):
        used = {m for s in SECTORS.values() for m in s["metrics"]}
        self.assertEqual(used, set(METRICS))
        for key, spec in METRICS.items():
            x = ratio({spec["numerator"]: 1, spec["denominator"]: 2}, key)
            self.assertEqual(x, {"%": 50, "days": 182.5}.get(spec["unit"], 0.5))
        self.assertAlmostEqual(
            server.industry_valuation(
                "bank",
                dict(roe=0.14, cost_of_equity=0.1, growth=0.02, book_per_share=10),
            )["per_share"],
            15,
        )
        self.assertEqual(
            sector_value("reit", dict(peer_multiple=10, affo_per_share=2))["per_share"],
            20,
        )
        self.assertEqual(
            sector_value(
                "auto", dict(peer_multiple=8, ebitda=10, net_debt=20, shares=3)
            )["per_share"],
            20,
        )
        for industry, inputs in [
            ("bank", dict(roe=0.1, cost_of_equity=0.08, growth=0.08)),
            ("other", {}),
            ("reit", {}),
            ("auto", dict(peer_multiple=1, ebitda=1, net_debt=2, shares=2)),
            ("auto", dict(mock=True)),
        ]:
            self.assertIn("error", server.industry_valuation(industry, inputs))


class Supplements(unittest.TestCase):
    def test_filing_sources(self):
        with patch.object(supplements.yf, "Ticker") as stock:
            stock.return_value.get_sec_filings.return_value = [
                dict(
                    type="10-K",
                    date="2025-01-01",
                    edgarUrl="https://www.sec.gov/report",
                ),
                dict(
                    type="10-K",
                    date="2024-01-01",
                    edgarUrl="https://www.sec.gov.invalid/report",
                ),
                dict(type="4", date="2025-02-02"),
            ]
            result = server.get_sec_filings("AAPL", ["10-K"], source="yahoo")
            self.assertEqual(result["count"], 2)
            self.assertIsNone(result["filings"][1]["url"])
        self.assertIn("error", server.get_sec_filings("AAPL", source="other"))
        self.assertIn("error", server.get_sec_filings("ZZZZZ", source="yahoo"))

    def test_submission_index(self):
        with patch.object(supplements.requests, "get") as fetch:
            response = fetch.return_value.__enter__.return_value
            payload = {
                "cik": "320193",
                "filings": {
                    "recent": {
                        "form": ["10-K", "10-K", "8-K"],
                        "accessionNumber": ["0000320193-24-000123", "bad"],
                        "filingDate": ["2024-11-01"],
                    }
                },
            }
            response.iter_content.return_value = [json.dumps(payload).encode()]
            result = server.get_sec_filings("AAPL", ["10-K"], source="submissions")
            self.assertEqual(result["count"], 1)
            response.iter_content.return_value = [b'{"cik":1}']
            self.assertIn("error", server.get_sec_filings("AAPL", source="submissions"))

    def test_single_source(self):
        with patch.object(supplements.yf, "Ticker") as stock:
            ticker = stock.return_value
            ticker.info = {"financialCurrency": "USD"}
            ticker.balance_sheet = pd.DataFrame(
                {pd.Timestamp("2025-12-31"): [1]}, index=["Total Assets"]
            )
            ticker.income_stmt = pd.DataFrame(
                {pd.Timestamp("2024-12-31"): [2]}, index=["Total Revenue"]
            )
            ticker.cashflow = pd.DataFrame()
            r = server.get_annual_financials("AAPL")
            self.assertEqual(r["verification"], "single_source")
            self.assertNotIn("revenue", r["annual"][0])
            ticker.info = {}
            self.assertIn("error", server.get_annual_financials("AAPL"))
            self.assertIn("error", server.get_annual_financials("?"))
