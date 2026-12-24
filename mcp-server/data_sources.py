"""Unified data source: yfinance + cache + all other sources."""
import yfinance as yf
import json
import math
from pathlib import Path
from data_cache import Cache


class UnifiedDataSource:
    def __init__(self, cache=None):
        self.cache = cache or Cache()

    def get_ticker_info(self, ticker):
        cached = self.cache.get_fundamentals(ticker)
        if cached:
            return cached
        try:
            t = yf.Ticker(ticker)
            info = t.info
            if not info:
                return self._mock_ticker_info(ticker)
            result = {
                "ticker": ticker,
                "name": info.get("longName", info.get("shortName", ticker)),
                "sector": info.get("sector", "N/A"),
                "regularMarketPrice": info.get("regularMarketPrice") or info.get("currentPrice"),
                "regularMarketTime": info.get("regularMarketTime"),
                "previousClose": info.get("previousClose"),
                "shares_outstanding": info.get("sharesOutstanding"),
                "market_cap": info.get("marketCap"),
                "pe_ttm": info.get("trailingPE"),
                "pb": info.get("priceToBook"),
                "dividend_yield": info.get("dividendYield"),
                "currency": info.get("currency", "USD"),
                "exchange": info.get("exchange", ""),
                "country": info.get("country", ""),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
                "avg_volume": info.get("averageVolume"),
                "employees": info.get("fullTimeEmployees"),
                "website": info.get("website", ""),
                "business_summary": (info.get("longBusinessSummary") or "")[:500],
            }
            self.cache.set_fundamentals(ticker, result)
            return result
        except Exception:
            return self._mock_ticker_info(ticker)

    def get_price_history(self, ticker, period="1y", interval="1d"):
        cache_key = f"price:{ticker}:{period}:{interval}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        try:
            t = yf.Ticker(ticker)
            hist = t.history(period=period, interval=interval)
            if hist.empty:
                return self._mock_price_history(ticker, period)
            data = []
            MAX_ROWS = 100  # token bound: cap price history output
            precision = 6 if ticker.endswith("=X") else 2
            for row in hist.tail(MAX_ROWS).itertuples():
                data.append(
                    {
                        "date": row.Index.strftime("%Y-%m-%d"),
                        "open": round(float(row.Open), precision),
                        "high": round(float(row.High), precision),
                        "low": round(float(row.Low), precision),
                        "close": round(float(row.Close), precision),
                        "volume": int(row.Volume),
                    }
                )
            result = {
                "ticker": ticker,
                "period": period,
                "interval": interval,
                "data": data,
            }
            self.cache.set(cache_key, result, ttl_seconds=3600)
            return result
        except Exception:
            return self._mock_price_history(ticker, period)

    def get_ah_spread(self, h_ticker):
        """Compare daily closes on the most recent common trading date in CNY."""
        h_ticker = h_ticker.upper()
        tickers = json.loads(Path(__file__).with_name("ticker_map.json").read_text())["tickers"]
        a_share = tickers.get(h_ticker, {}).get("a_share")
        result = {"h_ticker": h_ticker, "a_ticker": a_share, "spread_pct": None}
        if not a_share:
            return {**result, "note": "No A-share mapping"}

        series = []
        for symbol in (h_ticker, a_share.replace(".SH", ".SS"), "HKDCNY=X"):
            quotes = self.get_price_history(symbol, period="1mo")
            if quotes.get("mock") or quotes.get("error"):
                return {**result, "error": f"Missing verified prices for {symbol}"}
            series.append({r["date"]: r["close"] for r in quotes["data"]
                           if math.isfinite(r["close"]) and r["close"] > 0})
        common = set.intersection(*(set(prices) for prices in series))
        if not common:
            return {**result, "error": "No common trading date"}
        date = max(common)
        h_price, a_price, fx = (prices[date] for prices in series)
        spread = round((a_price / (h_price * fx) - 1) * 100, 2)
        return {**result, "date": date, "h_price": h_price, "a_price_cny": a_price,
                "cny_per_hkd": fx, "spread_pct": spread,
                "premium_discount": "premium" if spread > 0 else "discount" if spread < 0 else "par"}

    def _mock_ticker_info(self, ticker):
        return {
            "ticker": ticker,
            "name": f"Mock Company {ticker}",
            "sector": "Technology",
            "market_cap": 1000000000,
            "pe_ttm": 15.0,
            "currency": "HKD" if ".HK" in ticker else "USD",
            "mock": True,
        }

    def _mock_price_history(self, ticker, period):
        import random
        from datetime import date, timedelta

        data = []
        base = 100
        for i in range(30):
            d = date.today() - timedelta(days=i)
            change = random.uniform(-0.02, 0.02)
            close = base * (1 + change)
            data.append(
                {
                    "date": d.strftime("%Y-%m-%d"),
                    "open": round(close * 0.99, 2),
                    "high": round(close * 1.01, 2),
                    "low": round(close * 0.98, 2),
                    "close": round(close, 2),
                    "volume": random.randint(1000000, 10000000),
                }
            )
            base = close
        return {
            "ticker": ticker,
            "period": period,
            "interval": "1d",
            "data": data,
            "mock": True,
        }
