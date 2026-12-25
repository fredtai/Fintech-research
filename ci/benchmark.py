"""Offline CPU time medians, run with python ci/benchmark.py [checkout]."""

import io
import sys
import tempfile
import time
import timeit
from contextlib import redirect_stdout
from pathlib import Path
from statistics import median
from unittest.mock import patch

import pandas as pd

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "scripts"), str(root / "mcp-server")]
import data_sources
import valuation
from data_cache import Cache


def measure(label, func, count):
    seconds = (
        median(timeit.repeat(func, number=count, repeat=7, timer=time.process_time))
        / count
    )
    print(f"{label}: {seconds * 1000:.3f} ms")


def demo():
    with redirect_stdout(io.StringIO()):
        valuation.run(valuation.DEMO)


def history():
    result = source.get_price_history("AAPL")
    assert not result.get("mock") and len(result["data"]) == 100


measure("valuation demo (2000 samples)", demo, 10)
frame = pd.DataFrame(
    {k: range(250) for k in ["Open", "High", "Low", "Close", "Volume"]},
    index=pd.date_range("2024-01-01", periods=250),
    dtype=float,
)
with (
    tempfile.TemporaryDirectory() as temp,
    patch.object(data_sources.yf, "Ticker") as ticker,
):
    ticker.return_value.history.return_value = frame
    cache = Cache(Path(temp) / "cache.db")
    source = data_sources.UnifiedDataSource(cache)
    with patch.object(cache, "get", return_value=None):
        measure("history forced miss (fixture + SQLite write)", history, 50)
    ticker.reset_mock()
    measure("history hit (SQLite read)", history, 100)
    ticker.assert_not_called()

# Isolate concurrency overhead from provider latency using ten distinct symbols.
with patch("data_cache.Cache", return_value=Cache(":memory:")):
    import server


def delayed_quote(ticker):
    time.sleep(0.05)
    return {"ticker": ticker}


symbols = [f"T{i}" for i in range(10)]
with patch.object(server.ds, "get_ticker_info", side_effect=delayed_quote):
    for label, call in [
        ("serial", lambda: [delayed_quote(t) for t in symbols]),
        ("batch", lambda: server.batch_ticker_info(symbols)["results"]),
    ]:
        assert [item["ticker"] for item in call()] == symbols
        elapsed = median(timeit.repeat(call, number=1, repeat=5))
        print(f"{label} (10 x 50ms fixture, wall): {elapsed * 1000:.1f} ms")
