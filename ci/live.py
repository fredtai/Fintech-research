"""Small read-only probes. No keys, raw responses or exception messages in output."""
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp-server"))
import yfinance as yf
import server
from statement_check import sec_balance, reconcile

rows = []


def probe(name, fetch, validate, enabled=True):
    started = time.perf_counter()
    status = "no-key"
    data = None
    if enabled:
        try:
            data = fetch()
            if isinstance(data, dict) and (data.get("mock") or data.get("error")):
                status = "invalid-response-" + str(data.get("error", "mock"))[:70]
            else:
                status = "ok" if validate(data) else ("mismatch" if isinstance(data, dict) and data.get("status") == "mismatch" else "empty-or-invalid")
        except Exception as exc:
            status = type(exc).__name__
            if getattr(exc, "response", None) is not None:
                status += f"-{exc.response.status_code}"
    rows.append(f"{name}={status} ({(time.perf_counter()-started)*1000:.0f}ms)")
    return data if status == "ok" else None


probe("Yahoo-OHLC", lambda: server.get_price_history("AAPL", "1mo"),
      lambda x: bool(x["data"]) and 0 < x["data"][-1]["close"] < math.inf)
sec = probe("SEC-XBRL", lambda: sec_balance("AAPL"), lambda x: x["values"]["Assets"] > 0)
company = yf.Ticker("AAPL")
annual = probe("Yahoo-annual", lambda: company.balance_sheet, lambda x: not x.empty)
if annual is not None:
    print("::notice::Yahoo periods " + str(list(annual.columns.strftime("%Y-%m-%d"))) + " reporting currency " + str(company.info.get("financialCurrency")))
    # Apple FY2024 Form 10-K, consolidated balance sheets in millions of USD.
    # https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm
    historical = {"date": "2024-09-28", "filed": "2024-11-01", "accession": "0000320193-24-000123",
                  "values": {"Assets": 364980000000, "StockholdersEquity": 56950000000}}
    # Compare raw figures against a fixed USD filing even when Yahoo omits currency.
    # This historical regression check never marks the live multi-source tool matched.
    historical_frame = annual.loc[:, annual.columns.strftime("%Y-%m-%d") == historical["date"]]
    probe("AAPL-2024-numeric-only", lambda: reconcile(historical, historical_frame, "USD"),
          lambda x: x["status"] == "matched")
if sec and annual is not None:
    result = probe("AAPL-USD", lambda: reconcile(sec, annual, company.info.get("financialCurrency")),
                   lambda x: x["status"] == "matched")
    if result:
        rows.append(f'Assets+Equity={result["status"]} {result["date"]} {result["accession"]}')
probe("SEC-filings", lambda: server.get_sec_filings("AAPL", ["10-K"], 1),
      lambda x: bool(x["filings"] and x["filings"][0]["url"]))
probe("HKEX", lambda: server.get_hkex_disclosures("0700", limit=1),
      lambda x: bool(x["announcements"] and x["announcements"][0]["title"]))
probe("RSS", lambda: server.get_news_signals("the", "rss", 1), lambda x: bool(x["articles"]))
probe("FRED", lambda: server.get_macro_data("DGS10"), lambda x: bool(x["data"]), bool(os.getenv("FRED_API_KEY")))
probe("NewsAPI", lambda: server.get_news_signals("Apple", limit=1),
      lambda x: bool(x["articles"]), bool(os.getenv("NEWS_API_KEY")))
for row in rows:
    level = "notice" if any(flag in row for flag in ("=ok ", "=no-key ", "=matched ")) else "warning"
    print(f"::{level}::" + row.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D"))
with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a") as summary:
    print("\n".join(f"- {row}" for row in rows), file=summary)
if any("=mismatch " in r for r in rows) or not any("=ok " in r for r in rows):
    sys.exit(1)
