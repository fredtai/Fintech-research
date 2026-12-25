import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import requests
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
MCP = ROOT / "mcp-server"
sys.path.insert(0, str(MCP))

import statement_check
import metrics
import data_cache
import data_sources
import fred_client
import hkex_scraper
import news_client
import sec_client

with patch.object(data_cache, "Cache", return_value=data_cache.Cache(":memory:")):
    import server


def stream(body):
    response = requests.Response()
    response.status_code = 200
    response.raw = io.BytesIO(body.encode())
    return response


class Transport(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(
                MCP,
                Path(tmp) / "mcp-server",
                ignore=shutil.ignore_patterns("cache.db*", "__pycache__"),
            )
            shutil.copytree(ROOT / "docs", Path(tmp) / "docs")
            for folder in ("config", "scripts"):
                shutil.copytree(ROOT / folder, Path(tmp) / folder)
            config = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"][
                "fintech-equity-data"
            ]
            params = StdioServerParameters(
                command=sys.executable, args=config["args"], cwd=tmp
            )
            async with stdio_client(params) as pipes, ClientSession(*pipes) as session:
                await session.initialize()
                names = {tool.name for tool in (await session.list_tools()).tools}
                self.assertEqual(
                    names,
                    {
                        "run_sql",
                        "get_ticker_info",
                        "get_price_history",
                        "get_sec_filings",
                        "get_hkex_disclosures",
                        "get_macro_data",
                        "get_news_signals",
                        "fiscal_calendar",
                        "batch_ticker_info",
                        "get_ah_spread",
                        "get_service_metrics",
                        "get_annual_financials",
                        "industry_benchmark",
                        "peer_universe",
                        "benchmark_history",
                        "statement_versions",
                        "valuation_backtest",
                        "run_research",
                        "compare_valuations",
                        "industry_valuation",
                        "plan_research",
                        "resolve_industry",
                        "cross_check_financials",
                    },
                )
                result = await session.call_tool("fiscal_calendar", {"action": "list"})
                planned = await session.call_tool(
                    "plan_research", {"query": "腾讯财报和估值"}
                )
                self.assertEqual(
                    json.loads(planned.content[0].text)["context"]["intents"],
                    ["earnings", "value"],
                )
                self.assertFalse(result.isError)
                self.assertIn(
                    "9988.HK", json.loads(result.content[0].text)["fiscal_calendars"]
                )


class Tools(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(
            server.fiscal_calendar("get", "9988.HK")["fiscal_year_end"], "03-31"
        )
        self.assertEqual(
            server.fiscal_calendar("quarter_end", "9988.HK", 2026, 1)[
                "quarter_end_date"
            ],
            "2025-06-30",
        )
        self.assertIn("error", server.fiscal_calendar("quarter_end", "9988.HK"))
        self.assertIn("error", server.fiscal_calendar("get", "UNKNOWN"))

    def test_sql(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, "DIR", tmp):
            data_cache.Cache(Path(tmp) / "cache.db")
            self.assertIn("error", server.run_sql("DELETE FROM cache"))
            self.assertIn("error", server.run_sql("PRAGMA user_version=42"))
            self.assertEqual(
                server.run_sql("SELECT ? AS n", [123])["rows"], [{"n": 123}]
            )
            self.assertEqual(
                server.run_sql(
                    "WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n WHERE x<30) SELECT x FROM n"
                )["row_count"],
                20,
            )

    def test_expiration(self):
        cache = data_cache.Cache(":memory:")
        cache.set("key", {"a": 1}, -1)
        self.assertIsNone(cache.get("key"))
        cache.set_fundamentals("AAPL", {"a": 2}, ttl_seconds=-1)
        self.assertIsNone(cache.get_fundamentals("AAPL"))

    def test_existing_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cache.db"
            with sqlite3.connect(path) as conn:
                conn.executescript("""CREATE TABLE fundamentals(ticker TEXT PRIMARY KEY, data TEXT);
                                    INSERT INTO fundamentals VALUES ('OLD','{"price":1}');""")
            conn.close()
            cache = data_cache.Cache(path)
            self.assertIsNone(cache.get_fundamentals("OLD"))
            cache.set_fundamentals("OLD", {"price": 2})
            self.assertEqual(
                data_cache.Cache(path).get_fundamentals("OLD"), {"price": 2}
            )

    @patch.object(data_sources.yf, "Ticker")
    def test_quotes(self, ticker):
        ticker.return_value.info = {"regularMarketPrice": 100, "marketCap": 1234}
        source = data_sources.UnifiedDataSource(data_cache.Cache(":memory:"))
        for _ in range(2):
            self.assertEqual(source.get_ticker_info("AAPL")["regularMarketPrice"], 100)
        ticker.assert_called_once_with("AAPL")

    @patch.object(data_sources.yf, "Ticker")
    def test_history(self, ticker):
        ticker.return_value.history.return_value = pd.DataFrame(
            {k: range(150) for k in ["Open", "High", "Low", "Close", "Volume"]},
            index=pd.date_range("2024-01-01", periods=150),
        )
        source = data_sources.UnifiedDataSource(data_cache.Cache(":memory:"))
        result = source.get_price_history("AAPL")
        self.assertEqual(len(result["data"]), 100)
        self.assertEqual(result["data"][0]["close"], 50)
        self.assertEqual(source.get_price_history("AAPL"), result)
        ticker.assert_called_once()

    def test_bounds(self):
        self.assertIn("error", server.get_price_history("AAPL", "invalid"))
        with patch.object(server.ds, "get_ticker_info", return_value={}) as lookup:
            self.assertEqual(server.batch_ticker_info(["AAPL"] * 12)["count"], 10)
            lookup.assert_called_once_with("AAPL")

    @patch.dict(os.environ, FRED_API_KEY="test")
    def test_fred(self):
        body = '{"observations":[{"date":"2025-01-01","value":"."},{"date":"2025-01-02","value":"4.2"}]}'
        with patch.object(fred_client._session, "get", return_value=stream(body)):
            self.assertEqual(
                server.get_macro_data("DGS10")["data"],
                [{"date": "2025-01-02", "value": "4.2"}],
            )

    @patch.dict(os.environ, NEWS_API_KEY="test")
    def test_news(self):
        with patch.object(
            news_client._session,
            "get",
            return_value=stream('{"articles":[{"title":"Test"}]}'),
        ):
            result = server.get_news_signals("AAPL")
            self.assertEqual(result["articles"][0]["title"], "Test")
            self.assertFalse(result.get("mock"))

    def test_sec(self):
        atom = '<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Report</title></entry></feed>'
        with patch.object(
            sec_client._session, "get", return_value=stream(atom)
        ) as fetch:
            result = server.get_sec_filings("NVDA", ["10-K"])
            self.assertEqual(fetch.call_args.kwargs["params"]["CIK"], "0001045810")
            self.assertEqual(result["filings"][0]["description"], "Report")

    def test_hkex(self):
        prefix = 'callback({"stockInfo":[{"code":"00700","stockId":1}]})'
        results = json.dumps(
            {
                "result": [
                    {
                        "STOCK_CODE": "00700",
                        "TITLE": "Report",
                        "DATE_TIME": "2025-01-01",
                        "FILE_LINK": "/report.pdf",
                    }
                ]
            }
        )
        with (
            patch.object(
                hkex_scraper._session,
                "get",
                side_effect=[stream(prefix), stream(results)],
            ),
            patch.object(hkex_scraper.time, "sleep"),
        ):
            self.assertEqual(
                server.get_hkex_disclosures("0700")["announcements"][0]["title"],
                "Report",
            )

    def test_latest_filing_across_forms(self):
        def atom(date):
            return stream(
                f'<feed xmlns="http://www.w3.org/2005/Atom"><entry><updated>{date}</updated></entry></feed>'
            )

        responses = [atom("2025-01-01"), atom("2025-03-01")]
        with patch.object(sec_client._session, "get", side_effect=responses):
            result = server.get_sec_filings("AAPL", ["10-K", "8-K"], limit=1)
            self.assertEqual(result["filings"][0]["form_type"], "8-K")

    def test_rss_filters_before_limiting(self):
        rss = '<rss version="2.0"><channel><item><title>Unrelated</title></item><item><title>Apple results</title></item></channel></rss>'
        with patch.object(news_client._session, "get", return_value=stream(rss)):
            result = server.get_news_signals("apple", "rss", 1)
            self.assertEqual(result["articles"][0]["title"], "Apple results")

    def test_fallback_and_size_limit(self):
        with patch.object(fred_client._session, "get", return_value=stream("bad json")):
            self.assertTrue(server.get_macro_data("DGS10")["error"])
        with patch.object(
            fred_client._session, "get", return_value=stream("x" * (1024**2 + 1))
        ):
            self.assertIn("error", server.get_macro_data("DGS10"))
        self.assertTrue(server.get_sec_filings("ZZZZZ")["error"])

    def test_ah_aligns_dates_and_preserves_parity(self):
        def quotes(date, close):
            return {"data": [{"date": date, "close": close}]}

        h = quotes("2025-01-01", 100)
        h["data"].append({"date": "2025-01-02", "close": 102})
        with patch.object(
            server.ds,
            "get_price_history",
            side_effect=[h, quotes("2025-01-01", 90), quotes("2025-01-01", 0.9)],
        ):
            result = server.get_ah_spread("1211.HK")
            self.assertEqual(result["spread_pct"], 0)
            self.assertEqual(result["premium_discount"], "par")
        with patch.object(
            server.ds,
            "get_price_history",
            side_effect=[h, quotes("2025-01-02", 90), quotes("2025-01-01", 0.9)],
        ):
            self.assertIn("error", server.get_ah_spread("1211.HK"))

    def test_provider_failures_are_errors(self):
        with patch.object(data_sources.yf, "Ticker", side_effect=OSError):
            self.assertTrue(server.get_price_history("MSFT")["error"])
            self.assertTrue(server.get_ticker_info("MSFT")["error"])

    @patch.object(
        data_sources.yf,
        "Ticker",
        side_effect=AssertionError("Unexpected network access"),
    )
    def test_ah(self, ticker):
        def history(ticker, period):
            return {
                "data": [
                    {
                        "date": "2025-01-02",
                        "close": {"2318.HK": 100, "601318.SS": 99, "HKDCNY=X": 0.9}[
                            ticker
                        ],
                    }
                ]
            }

        with patch.object(server.ds, "get_price_history", side_effect=history):
            self.assertAlmostEqual(server.get_ah_spread("2318.HK")["spread_pct"], 10)
            self.assertIsNone(server.get_ah_spread("1810.HK")["a_ticker"])
        with patch.object(server.ds, "get_price_history", return_value={"mock": True}):
            self.assertIsNone(server.get_ah_spread("2318.HK")["spread_pct"])


class Reliability(unittest.TestCase):
    def test_concurrent_unique_batch_partial_failure(self):
        import threading

        barrier = threading.Barrier(4, timeout=4)

        def get(ticker):
            barrier.wait()
            if ticker == "C":
                raise OSError
            return {"ticker": ticker}

        with patch.object(server.ds, "get_ticker_info", side_effect=get) as lookup:
            batch = server.batch_ticker_info(["A", "B", "A", "C", "D"])
        self.assertEqual(lookup.call_count, 4)
        self.assertEqual(
            [r["ticker"] for r in batch["results"]], ["A", "B", "A", "C", "D"]
        )
        self.assertIn("error", batch["results"][3])

    def test_telemetry_and_mock_cache(self):
        cache = data_cache.Cache(":memory:")
        cache.set_fundamentals("A", {"mock": True, "market_cap": 99})
        source = data_sources.UnifiedDataSource(cache)
        old = server.get_service_metrics()["cache"].get("fundamentals", {})
        with patch.object(data_sources.yf, "Ticker") as ticker:
            ticker.return_value.info = {"marketCap": 22}
            self.assertEqual(source.get_ticker_info("A")["market_cap"], 22)
            self.assertEqual(source.get_ticker_info("A")["market_cap"], 22)
            ticker.assert_called_once()
        snapshot = server.get_service_metrics()
        cache_metrics = snapshot["cache"]["fundamentals"]
        for key in ["hits", "misses"]:
            self.assertEqual(cache_metrics[key] - old.get(key, 0), 1)
        self.assertGreater(snapshot["api"]["yahoo_info"]["p95_ms"], 0)
        self.assertGreater(cache_metrics["hit_rate"], 0)

    def test_metrics_window(self):
        for _ in range(300):
            metrics.measure("test", lambda: {})
        with self.assertRaises(ValueError):
            metrics.measure("test", lambda: int("bad"))
        row = metrics.snapshot()["api"]["test"]
        self.assertEqual(row["samples"], 256)
        self.assertEqual(row["errors_total"], 1)

    def test_no_synthetic_data(self):
        with patch.object(data_sources.yf, "Ticker") as ticker:
            ticker.return_value.info = {}
            ticker.return_value.history.return_value = pd.DataFrame()
            self.assertNotIn("market_cap", server.get_ticker_info("ZZZ"))
            self.assertEqual(server.get_price_history("ZZZ")["data"], [])
        with patch.object(news_client, "_RSS_FEEDS", []):
            self.assertEqual(server.get_news_signals("ZZZ", "rss")["articles"], [])
        self.assertEqual(server.get_sec_filings("ZZZZZ")["filings"], [])
        with patch.object(hkex_scraper._session, "get", side_effect=requests.Timeout):
            self.assertIn("error", server.get_hkex_disclosures("0700"))
        with patch.object(fred_client._session, "get", side_effect=requests.Timeout):
            self.assertIn("error", server.get_macro_data("DGS10"))
        with patch.object(sec_client._session, "get", side_effect=requests.Timeout):
            self.assertIn("error", server.get_sec_filings("AAPL"))

    def test_invalid_requests(self):
        for func, args in [
            (server.get_ticker_info, ["?"]),
            (server.get_price_history, ["?"]),
            (server.get_price_history, ["A", "1y", "bad"]),
            (server.get_sec_filings, ["?"]),
            (server.get_hkex_disclosures, ["?"]),
            (server.get_news_signals, [""]),
            (server.get_news_signals, ["x", "bad"]),
            (server.get_macro_data, ["?"]),
            (server.get_ah_spread, ["?"]),
            (server.batch_ticker_info, [[]]),
            (server.batch_ticker_info, [["?"]]),
            (server.fiscal_calendar, ["get", "?"]),
            (server.fiscal_calendar, ["get", "9988.HK", 1999]),
            (server.fiscal_calendar, ["get", "9988.HK", 2020, 5]),
            (server.run_sql, [""]),
            (server.run_sql, ["bad"]),
            (server.run_sql, ["SELECT 1; SELECT 1"]),
            (server.cross_check_financials, ["?"]),
            (server.cross_check_financials, ["ZZZZZ"]),
        ]:
            self.assertIn("error", func(*args))
        self.assertIn(
            "earnings_date_estimate",
            server.fiscal_calendar("get_next_earnings", "9988.HK"),
        )

    def test_cache_history_limit_and_clear(self):
        cache = data_cache.Cache(":memory:")
        cache.set_price_history(
            "X",
            [
                dict(date=str(i), open=i, high=i, low=i, close=i, volume=i)
                for i in range(100, 201)
            ],
        )
        rows = cache.get_price_history("X")
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows[0]["date"], "200")
        cache.set("test", {}, -1)
        cache.clear_expired()
        self.assertIsNone(cache.get("test"))


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.sec = {
            "accession": "a",
            "date": "2024-09-28",
            "filed": "2024-11-01",
            "values": {"Assets": 100, "StockholdersEquity": 50},
        }
        self.df = pd.DataFrame(
            {pd.Timestamp("2024-09-28"): [100, 50]},
            index=["Total Assets", "Stockholders Equity"],
        )

    def test_statement_api(self):
        payload = {
            "cik": 320193,
            "facts": {
                "us-gaap": {
                    key: {
                        "units": {
                            "USD": [
                                dict(
                                    form="10-K",
                                    end=self.sec["date"],
                                    filed=self.sec["filed"],
                                    accn="a",
                                    val=value,
                                )
                            ]
                        }
                    }
                    for key, value in self.sec["values"].items()
                }
            },
        }
        with (
            patch.object(
                statement_check.requests,
                "get",
                return_value=stream(json.dumps(payload)),
            ),
            patch.object(statement_check.yf, "Ticker") as ticker,
        ):
            ticker.return_value.balance_sheet = self.df
            ticker.return_value.info = {"financialCurrency": "USD"}
            result = server.cross_check_financials("aapl")
            self.assertEqual(result["status"], "matched")
            self.assertEqual(result["fields"]["Assets"]["difference"], 0)
        with patch.object(statement_check.requests, "get", side_effect=OSError):
            self.assertEqual(
                server.cross_check_financials("AAPL")["status"], "unavailable"
            )

    def test_period_currency_and_disagreement(self):
        for frame, currency in [
            (self.df, "CNY"),
            (self.df, None),
            (self.df.iloc[:1], "USD"),
            (
                self.df.rename(
                    columns={self.df.columns[0]: pd.Timestamp("2025-01-01")}
                ),
                "USD",
            ),
            (self.df * float("nan"), "USD"),
        ]:
            self.assertEqual(
                statement_check.reconcile(self.sec, frame, currency)["status"],
                "unavailable",
            )
        mismatch = statement_check.reconcile(self.sec, self.df * 2, "USD")
        self.assertEqual(mismatch["status"], "mismatch")
        self.assertEqual(mismatch["fields"]["Assets"]["difference"], 100)

    def test_no_mixing_filings(self):
        fact = dict(
            form="10-K", end="2024-12-31", filed="2025-01-31", accn="a", val=100
        )
        facts = {
            "Assets": {
                "units": {"USD": [fact, dict(fact, form="10-Q", end="2025-03-31")]}
            },
            "StockholdersEquity": {
                "units": {
                    "USD": [
                        dict(fact, accn="b", form="10-K/A", filed="2025-02-01", val=50)
                    ]
                }
            },
        }
        self.assertNotIn("Assets", statement_check.latest_balance(facts)["values"])
        facts["Assets"]["units"]["USD"].append(dict(fact, val=20))
        with self.assertRaises(ValueError):
            statement_check.latest_balance(facts)

    def test_apple_month_end_labels_are_issuer_specific(self):
        frame = self.df.rename(columns={self.df.columns[0]: pd.Timestamp("2024-09-30")})
        self.assertEqual(
            statement_check.reconcile(self.sec, frame, "USD", "AAPL")["status"],
            "matched",
        )
        self.assertEqual(
            statement_check.reconcile(self.sec, frame, "USD", "MSFT")["status"],
            "unavailable",
        )

    def test_cik_and_size_checks(self):
        for body in ['{"cik": 1}', " " * (16 * 1024**2 + 1)]:
            with (
                patch.object(
                    statement_check.requests, "get", return_value=stream(body)
                ),
                self.assertRaises(ValueError),
            ):
                statement_check.sec_balance("AAPL")


class AdapterLimits(unittest.TestCase):
    def test_bad_quote_rows(self):
        frame = pd.DataFrame(
            {
                k: [float("nan"), 10.0]
                for k in ("Open", "High", "Low", "Close", "Volume")
            },
            index=pd.date_range("2025-01-01", periods=2),
        )
        source = data_sources.UnifiedDataSource(data_cache.Cache(":memory:"))
        with patch.object(data_sources.yf, "Ticker") as ticker:
            ticker.return_value.history.return_value = frame
            self.assertEqual(source.get_price_history("A")["dropped_rows"], 1)
            ticker.return_value.history.return_value = frame.iloc[:1]
            self.assertIn("error", source.get_price_history("B"))

    def test_hkex_unrelated_issuer_and_external_links(self):
        prefix = 'callback({"stockInfo":[{"code":"00700","stockId":1}]})'
        rows = [
            {"STOCK_CODE": "00005"},
            {"STOCK_CODE": "00700", "FILE_LINK": "https://example.org/x"},
        ]
        with (
            patch.object(
                hkex_scraper,
                "_get",
                side_effect=[prefix, json.dumps({"result": json.dumps(rows)})],
            ),
            patch.object(hkex_scraper.time, "sleep"),
        ):
            self.assertEqual(server.get_hkex_disclosures("0700")["count"], 0)
        self.assertIn("error", server.get_hkex_disclosures("7"))

    def test_sec_errors(self):
        resp = stream("")
        resp.status_code = 403
        with patch.object(sec_client._session, "get", return_value=resp):
            self.assertIn("403", server.get_sec_filings("AAPL")["error"])
        for problem in [requests.exceptions.SSLError, OSError]:
            with patch.object(sec_client._session, "get", side_effect=problem):
                self.assertIn("error", server.get_sec_filings("MSFT"))
        self.assertIn("error", server.get_sec_filings("0700.HK"))

    def test_fred_units_and_date_bounds(self):
        self.assertIn("error", fred_client.get_series("%"))
        with (
            patch.dict(os.environ, FRED_API_KEY="test"),
            patch.object(
                fred_client._session,
                "get",
                side_effect=lambda *a, **kw: stream('{"observations":[]}'),
            ) as fetch,
        ):
            for key, units in [
                ("DEXJPUS", "exchange_rate"),
                ("VIXCLS", "index_points"),
                ("CPIAUCSL", "index"),
            ]:
                self.assertEqual(
                    fred_client.get_series(key, "2024-01-01", "2025-01-01")["units"],
                    units,
                )
                self.assertEqual(
                    fetch.call_args.kwargs["params"]["observation_end"], "2025-01-01"
                )
            self.assertEqual(
                fred_client.get_series("FEDFUNDS", "invalid", "invalid")["frequency"],
                "daily",
            )
            self.assertNotIn("observation_start", fetch.call_args.kwargs["params"])

    def test_news_no_key_routes_to_rss(self):
        with (
            patch.dict(os.environ, NEWS_API_KEY=""),
            patch.object(news_client, "HAS_FEEDPARSER", False),
        ):
            self.assertIn("error", server.get_news_signals("AAPL"))
        with patch.object(news_client._session, "get", side_effect=requests.Timeout):
            self.assertIn("error", server.get_news_signals("AAPL", "rss"))

    @patch.dict(os.environ, FRED_API_KEY="")
    def test_fred_csv(self):
        csv = "observation_date,DGS10\n2025-01-01,4.1\n2025-01-02,.\n2025-01-03,4.3\n2025-01-04,4.4"
        with patch.object(fred_client._session, "get", return_value=stream(csv)) as get:
            r = fred_client.get_series("DGS10", "2025-01-02", limit=1)
            self.assertEqual(r["data"], [{"date": "2025-01-04", "value": "4.4"}])
            self.assertNotIn("api_key", get.call_args.kwargs["params"])
        with patch.object(
            fred_client._session, "get", return_value=stream("date,OTHER")
        ):
            self.assertIn("error", server.get_macro_data("DGS10"))

    def test_issuer_feed(self):
        with patch.object(
            news_client._session,
            "get",
            return_value=stream(
                '<rss version="2.0"><channel><item><title>New product</title></item></channel></rss>'
            ),
        ):
            self.assertIn("error", server.get_news_signals("invalid query", "yahoo"))
            self.assertEqual(
                server.get_news_signals("AAPL", "yahoo")["articles"][0]["source"],
                "Yahoo Finance RSS",
            )
