"""Candidate listings and annual peer cohorts. Never infer accounting alignment."""

import csv
from pathlib import Path
from scripts.industry import benchmark, classify, ratio, SECTORS

with (Path(__file__).resolve().parents[1] / "config/securities.csv").open(
    encoding="utf-8"
) as source:
    SECURITIES = list(csv.DictReader(source))


def universe(ticker, markets=None):
    ticker = ticker.upper().replace(".SH", ".SS")
    target = next((row for row in SECURITIES if row["ticker"] == ticker), None)
    if not target:
        raise ValueError("Listing not covered")
    if markets is None:
        markets = [target["market"]]
    if not markets or not set(markets) <= {"US", "CN", "HK"}:
        raise ValueError("Expected US, CN or HK markets")
    seen = {target["issuer"]}
    peers = []
    skipped = []
    for row in sorted(SECURITIES, key=lambda r: r["market"] != target["market"]):
        if (
            row["market"] not in markets
            or row["industry"] != target["industry"]
            or row["ticker"] == ticker
        ):
            continue
        if row["issuer"] in seen:
            skipped.append(row["ticker"])
            continue
        seen.add(row["issuer"])
        peers.append(row.copy())
    return {
        "target": target.copy(),
        "candidates": peers,
        "duplicate_listings": skipped,
        "requires_review": True,
        "scope": "Project mapping, not historical index membership",
    }


def history(ticker, metric, years, fetch):
    """Use a fixed current, domestic universe. No forward fills or currency conversion."""
    pool = universe(ticker)
    target = pool["target"]
    market = target["market"]
    if classify(target) != "auto" or market not in ("US", "CN"):
        raise ValueError("Automatic history only supports US or mainland auto groups")
    if (
        metric not in ("operating_margin", "gross_margin", "capex_ratio")
        or metric not in SECTORS["auto"]["metrics"]
    ):
        raise ValueError("Select operating_margin, gross_margin or capex_ratio")
    if (
        not years
        or len(years) > 5
        or any(type(y) is not int or not 2000 <= y <= 2100 for y in years)
    ):
        raise ValueError("Specify one to five fiscal years")
    cur, gaap = ("USD", "US GAAP") if market == "US" else ("CNY", "CAS")
    cohorts = {y: [] for y in sorted(set(years))}
    gaps = []
    for listing in [target, *pool["candidates"]]:
        symbol = listing["ticker"]
        report = fetch(symbol)
        valid = (
            not report.get("error")
            and not report.get("mock")
            and report.get("ticker") == symbol
            and report.get("currency") == cur
            and report.get("source") == "Yahoo Finance"
            and report.get("verification") == "single_source"
        )
        for year, rows in cohorts.items():
            day = f"{year}-12-31"
            matches = (
                [r for r in report.get("annual", []) if r.get("period_end") == day]
                if valid
                else []
            )
            if len(matches) != 1:
                gaps.append(
                    {
                        "ticker": symbol,
                        "year": year,
                        "reason": "missing or duplicate period"
                        if valid
                        else "unusable source or currency",
                    }
                )
                continue
            values = dict(matches[0])
            if type(values.get("capex")) in (float, int) and values["capex"] <= 0:
                values["capex_spend"] = -values["capex"]
            if ratio(values, metric) is None:
                gaps.append(
                    {
                        "ticker": symbol,
                        "year": year,
                        "reason": "missing or invalid metric",
                    }
                )
                continue
            rows.append(
                dict(
                    listing,
                    values=values,
                    source=report["source"],
                    accounting=gaap,
                    currency=cur,
                    basis="FY",
                    period_end=day,
                )
            )
    series = []
    for year, rows in cohorts.items():
        if not rows or rows[0]["ticker"] != target["ticker"]:
            item = {"status": "missing_target", "n": len(rows)}
        else:
            item = benchmark(rows[0], rows[1:], [metric])["metrics"][metric]
        series.append({"year": year, **item})
    return dict(
        ticker=target["ticker"],
        metric=metric,
        series=series,
        gaps=gaps,
        universe=pool,
        source="Yahoo Finance",
        verification="single_source",
        currency=cur,
        accounting_assumption=gaap,
        scope="Current cohort applied retrospectively, not point-in-time index data",
    )
