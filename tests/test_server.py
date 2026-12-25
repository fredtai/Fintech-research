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
                        "cross_check_financials",
                    },
                )
                result = await session.call_tool("fiscal_calendar", {"action": "list"})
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
        html = '<table class="table-responsive"><tbody><tr><td>2025-01-01</td><td>Report</td><td></td></tr></tbody></table>'
        with (
            patch.object(hkex_scraper._session, "get", return_value=stream(html)),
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
