"""Execute supported research tasks. No arbitrary tool dispatch or automatic writes."""

from datetime import date
from scripts.industry import number, sector_value
from scripts.evidence import backtest
from scripts.planner import plan
from scripts.universe import universe


def compare_models(industry, rows):
    if industry not in ("bank", "insurance") or not rows or len(rows) > 100:
        raise ValueError("Supply 1–100 matched financial-sector cases")
    scores = {}
    for key in ("justified_pb", "ddm"):
        cases = [dict(row, inputs=dict(row["models"][key], model=key)) for row in rows]
        scores[key] = backtest(industry, cases)
    return {
        "scores": scores,
        "n": len(rows),
        "lower_sample_mape": None
        if abs(scores["ddm"]["mape"] - scores["justified_pb"]["mape"]) < 1e-8
        else min(scores, key=lambda k: scores[k]["mape"]),
    }


def verify(ticker, year, check):
    sources = ["sec"] if "." not in ticker else []
    if ticker.endswith((".SS", ".SZ")):
        sources = ["eastmoney"]
    if ticker in ("MSFT", "AAPL") and year in (2024, 2025):
        sources.append("apple" if ticker == "AAPL" else "microsoft")
    attempts = []
    for source in sources:
        for n in range(2):
            try:
                result = check(ticker, source, None if source == "sec" else year)
            except (TimeoutError, ConnectionError):
                result = {"error": "Timeout"}
            status = result.get("status", "unavailable")
            stamp = result.get("period") or result.get("date")
            attempts.append({"source": source, "status": status})
            if result.get("mock"):
                return dict(status="blocked", attempts=attempts, score=0)
            if stamp and date.fromisoformat(stamp).year != year:
                attempts[-1]["status"] = "different_year"
                break
            if status == "mismatch":
                return dict(
                    status="blocked", attempts=attempts, score=0, evidence=result
                )
            fields = result.get("fields", {})
            required = {
                "sec": ["Assets", "StockholdersEquity"],
                "eastmoney": [
                    "Total Assets",
                    "Total Equity Gross Minority Interest",
                    "Total Liabilities Net Minority Interest",
                ],
            }.get(source, ["Total Assets", "Stockholders Equity"])
            complete = all(
                fields.get(k, {}).get("matches") is True
                and number(fields[k].get("yahoo"))
                for k in required
            )
            if (
                status == "matched"
                and stamp
                and complete
                and not result.get("error")
                and result.get("ticker", ticker) == ticker
            ):
                age = (date.today() - date.fromisoformat(stamp)).days
                if age < 0:
                    break
                parts = dict(
                    authority={
                        "sec": 35,
                        "microsoft": 35,
                        "apple": 30,
                        "eastmoney": 15,
                    }[source],
                    freshness=15 if age <= 550 else 5 if age <= 915 else 0,
                    coverage=25,
                    agreement=25,
                )
                return dict(
                    status="accepted",
                    score=sum(parts.values()),
                    components=parts,
                    attempts=attempts,
                    evidence=result,
                    scope=required,
                )
            if result.get("error") not in (
                "Timeout",
                "ReadTimeout",
                "ConnectTimeout",
                "ConnectionError",
            ):
                break
    return dict(status="unavailable", attempts=attempts, score=None)


def execute(query, year, inputs, check, annual):
    import re

    p = plan(query)
    ctx = p["context"]
    if (
        p["clarify"]
        or len(ctx["tickers"]) != 1
        or not 2000 <= year <= date.today().year
    ):
        raise ValueError("Specify one issuer, a supported annual query and fiscal year")
    for period in ctx["periods"]:
        if not re.fullmatch(rf"(?:FY\s*)?{year}年?", period, re.I):
            raise ValueError("Only one matching annual period is supported")
    ticker = ctx["tickers"][0]
    out = {}
    for task in p["tasks"]:
        key = task["id"]
        if any(out[k]["status"] != "accepted" for k in task["after"]):
            out[key] = {"status": "blocked", "reason": "prerequisite"}
        elif key == "earnings":
            data = annual(ticker)
            selected = [
                r
                for r in data.get("annual", [])
                if date.fromisoformat(r["period_end"]).year == year
            ]
            if (
                not data.get("mock")
                and not data.get("error")
                and data.get("verification") == "single_source"
                and data.get("source") == "Yahoo Finance"
                and data.get("ticker") == ticker
                and data.get("currency")
                and len(selected) == 1
                and all(
                    number(selected[0].get(k)) for k in ("assets", "revenue", "cfo")
                )
            ):
                out[key] = dict(
                    status="accepted",
                    annual=selected[0],
                    currency=data["currency"],
                    verification="single_source",
                )
            else:
                out[key] = {"status": "unavailable"}
        elif key == "verify":
            out[key] = verify(ticker, year, check)
            if "earnings" in out and out[key]["status"] == "accepted":
                evidence = out[key]["evidence"]
                snapshot = out["earnings"]
                value = evidence["fields"][out[key]["scope"][0]]["yahoo"]
                if (
                    abs(snapshot["annual"]["assets"] - value) > 1
                    or snapshot["currency"] != evidence["currency"]
                    or snapshot["annual"]["period_end"]
                    != (evidence.get("provider_period") or evidence.get("yahoo_date"))
                ):
                    out[key].update(
                        status="blocked", score=0, reason="annual snapshot changed"
                    )
        elif key == "peers" and not ctx["metrics"]:
            try:
                out[key] = {"status": "review", "pool": universe(ticker)}
            except ValueError:
                out[key] = {"status": "unavailable"}
        elif (
            key == "value"
            and inputs
            and not inputs.get("mock")
            and inputs.get("verification") != "mismatch"
            and "valuation_backtest" not in task["tools"]
        ):
            sector = universe(ticker)["target"]["industry"]
            if ctx["industries"] and ctx["industries"] != [sector]:
                raise ValueError("Industry conflict")
            if (
                ctx["models"]
                and inputs.get("model")
                and ctx["models"] != [inputs["model"]]
            ):
                raise ValueError("Model conflict")
            if len(ctx["models"]) > 1:
                raise ValueError("Select one model")
            data = dict(inputs)
            if ctx["models"]:
                data["model"] = ctx["models"][0]
            out[key] = dict(
                status="accepted",
                basis="caller_assumptions",
                **sector_value(sector, data),
            )
        else:
            out[key] = {"status": "host_required", "skill": task["skill"]}
    return dict(
        ticker=ticker,
        year=year,
        steps=out,
        complete=all(v["status"] == "accepted" for v in out.values()),
    )
