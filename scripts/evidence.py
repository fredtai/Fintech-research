"""Append-only statement observations and walk-forward model scoring."""

import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from statistics import mean
from scripts.industry import number, sector_value


def versions(path, ticker, report=None, as_of=None):
    cutoff = None
    if as_of is not None:
        when = datetime.fromisoformat(as_of)
        if not when.tzinfo or report is not None:
            raise ValueError("Use an offset-aware cutoff without refresh")
        cutoff = when.astimezone(timezone.utc).isoformat()
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS observations(
            id INTEGER PRIMARY KEY, ticker TEXT, period TEXT, provider TEXT,
            observed TEXT, payload TEXT)""")
        db.execute(
            "CREATE INDEX IF NOT EXISTS series ON observations(ticker,period,provider,id)"
        )
        if report is not None:
            if (
                report.get("ticker") != ticker
                or report.get("mock")
                or report.get("error")
                or report.get("verification") != "single_source"
                or report.get("source") != "Yahoo Finance"
            ):
                raise ValueError("Expected a clean annual observation")
            db.execute("BEGIN IMMEDIATE")
            seen = set()
            for row in report["annual"]:
                period = date.fromisoformat(row["period_end"]).isoformat()
                data = {k: v for k, v in row.items() if k != "period_end"}
                if (
                    period in seen
                    or not data
                    or not all(map(number, data.values()))
                    or not report["currency"]
                ):
                    raise ValueError("Invalid annual series")
                seen.add(period)
                payload = json.dumps(
                    dict(data, currency=report["currency"]), sort_keys=True
                )
                key = ticker, period, report["source"]
                last = db.execute(
                    "SELECT payload FROM observations WHERE ticker=? AND period=? AND provider=? ORDER BY id DESC LIMIT 1",
                    key,
                ).fetchone()
                if not last or json.loads(last[0]) != json.loads(payload):
                    db.execute(
                        "INSERT INTO observations(ticker,period,provider,observed,payload) VALUES(?,?,?,?,?)",
                        (*key, datetime.now(timezone.utc).isoformat(), payload),
                    )
        rows = db.execute(
            "SELECT id,period,provider,observed,payload FROM observations WHERE ticker=? AND (? IS NULL OR observed<=?) ORDER BY id DESC LIMIT 101",
            (ticker, cutoff, cutoff),
        ).fetchall()
        out = []
        previous = {}
        for ident, period, provider, stamp, raw in reversed(rows):
            fields = json.loads(raw)
            old = previous.get((period, provider))
            changed = (
                None
                if old is None
                else sorted(
                    k for k in fields.keys() | old.keys() if fields.get(k) != old.get(k)
                )
            )
            out.append(
                dict(
                    id=ident,
                    period=period,
                    source=provider,
                    observed=stamp,
                    values=fields,
                    changed=changed,
                )
            )
            previous[period, provider] = fields
        return dict(
            ticker=ticker,
            versions=out[::-1][:100],
            truncated=len(rows) > 100,
            verification="single_source",
        )


def backtest(industry, rows):
    """Score archived model inputs against a later price, never fit to outcomes."""
    if not 1 <= len(rows) <= 100:
        raise ValueError("Expected 1–100 dated observations")
    results = []
    seen = set()
    for row in rows:
        start = date.fromisoformat(row["as_of"])
        end = date.fromisoformat(row["outcome_date"])
        actual = row["actual_price"]
        if not (
            date.fromisoformat(row["available_on"]) <= start < end
            and number(actual)
            and actual > 0
            and row["source"]
            and row["currency"]
            and row["ticker"]
            and row["price_source"]
        ):
            raise ValueError("Check chronology, sources and price")
        if (
            (row["ticker"], start) in seen
            or row.get("mock")
            or row.get("verification") == "mismatch"
        ):
            raise ValueError("Repeated or invalid forecast")
        seen.add((row["ticker"], start))
        predicted = sector_value(industry, row["inputs"])
        if results and predicted["model"] != results[0]["model"]:
            raise ValueError("Do not pool different models")
        error = 100 * (predicted["per_share"] / actual - 1)
        if not number(error):
            raise ValueError("Nonfinite forecast error")
        results.append(
            dict(
                ticker=row["ticker"],
                model=predicted["model"],
                as_of=start.isoformat(),
                horizon_days=(end - start).days,
                forecast=predicted["per_share"],
                actual=actual,
                error_pct=error,
            )
        )
    return dict(
        model=predicted["model"],
        results=results,
        mape=mean(abs(r["error_pct"]) for r in results),
        bias_pct=mean(r["error_pct"] for r in results),
    )


def walk_forward(series):
    """Forecast next FY margin using the prior peer median, compare with persistence."""
    scores = []
    for prev, cur in zip(series, series[1:]):
        if prev["status"] == cur["status"] == "ok" and cur["year"] == prev["year"] + 1:
            scores.append(
                dict(
                    year=cur["year"],
                    prediction=prev["median"],
                    actual=cur["target"],
                    error=prev["median"] - cur["target"],
                    baseline_error=prev["target"] - cur["target"],
                )
            )
    return dict(
        rows=scores,
        mae_pp=mean(abs(r["error"]) for r in scores) if scores else None,
        baseline_mae_pp=mean(abs(r["baseline_error"]) for r in scores)
        if scores
        else None,
    )
