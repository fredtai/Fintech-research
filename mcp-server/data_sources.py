"""Unified data source: yfinance + cache + all other sources."""
import yfinance as yf
import json
import math
from pathlib import Path
from data_cache import Cache
from metrics import cache_hit, measure


class UnifiedDataSource:
    def __init__(self, cache=None):
        self.cache = cache or Cache()

    def get_ticker_info(self, ticker):
        cached = self.cache.get_fundamentals(ticker)
        if cache_hit("fundamentals", cached):
            return cached
        return measure("yahoo_info", self._fetch_info, ticker)

    def _fetch_info(self, ticker):
        try:
            t = yf.Ticker(ticker)
            info = t.info
            if not info or info.get("mock") or not any(info.get(k) is not None for k in ("marketCap","regularMarketPrice","currentPrice","previousClose")):
                return {"ticker": ticker, "error": "Fundamentals unavailable"}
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
                "currency": info.get("currency"),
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
            return {"ticker": ticker, "error": "Fundamentals unavailable"}

    def get_price_history(self, ticker, period="1y", interval="1d"):
        cache_key = f"price-v2:{ticker}:{period}:{interval}"
        cached = self.cache.get(cache_key)
        if cache_hit("prices", cached):
            return cached
        return measure("yahoo_history", self._fetch_history, ticker, period, interval, cache_key)

    def _fetch_history(self, ticker, period, interval, cache_key):
        try:
            t = yf.Ticker(ticker)
            hist = t.history(period=period, interval=interval)
            if hist.empty:
                return {"ticker": ticker, "data": [], "error": "History unavailable"}
            data = []
            MAX_ROWS = 100  # token bound: cap price history output
            precision = 6 if ticker.endswith("=X") else 2
            recent = hist.tail(MAX_ROWS)
            for row in recent.itertuples():
                if not all(math.isfinite(v) for v in (row.Open, row.High, row.Low, row.Close)):
                    continue
                data.append(
                    {
                        "date": row.Index.strftime("%Y-%m-%d"),
                        "open": round(float(row.Open), precision),
                        "high": round(float(row.High), precision),
                        "low": round(float(row.Low), precision),
                        "close": round(float(row.Close), precision),
                        "volume": int(row.Volume) if math.isfinite(row.Volume) else None,
                    }
                )
            if not data:
                return {"ticker": ticker, "data": [], "error": "No complete prices"}
            result = {
                "ticker": ticker,
                "dropped_rows": len(recent) - len(data),
                "period": period,
                "interval": interval,
                "data": data,
            }
            self.cache.set(cache_key, result, ttl_seconds=3600)
            return result
        except Exception as exc:
            return {"ticker": ticker, "data": [], "error": f"History unavailable ({type(exc).__name__})"}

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
