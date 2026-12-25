"""Reconcile the latest US 10-K with Yahoo's annual balance sheet."""

import json
import math

import requests
import yfinance as yf

from sec_client import get_company_tickers

FIELDS = {"Assets": "Total Assets", "StockholdersEquity": "Stockholders Equity"}


def sec_balance(ticker):
    cik = get_company_tickers()[ticker]["cik"].zfill(10)
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    with requests.get(
        url,
        headers={
            "User-Agent": "FintechEquityResearch/3 https://github.com/fredtai/fintech-equity-research"
        },
        timeout=20,
        stream=True,
    ) as response:
        response.raise_for_status()
        body = bytearray()
        for block in response.iter_content(65536):
            body.extend(block)
            if len(body) > 16 * 1024 * 1024:
                raise ValueError("SEC payload too large")
    report = json.loads(body)
    if int(report["cik"]) != int(cik):
        raise ValueError("CIK mismatch")
    return latest_balance(report["facts"]["us-gaap"])


def latest_balance(facts):
    # Comparative figures from another filing must never fill a missing value.
    filings = {}
    for field in (*FIELDS, "Liabilities"):
        for item in facts.get(field, {}).get("units", {}).get("USD", []):
            if item["form"] not in ("10-K", "10-K/A"):
                continue
            key = (item["end"], item["filed"], item["accn"])
            values = filings.setdefault(key, {})
            if field in values and values[field] != item["val"]:
                raise ValueError("Conflicting facts")
            values[field] = item["val"]
    end, filed, accession = max(filings)
    return {
        "date": end,
        "filed": filed,
        "accession": accession,
        "values": filings[end, filed, accession],
    }


def reconcile(sec, annual, currency, ticker=None):
    date = sec["date"]
    result = {
        "date": date,
        "accession": sec["accession"],
        "filed": sec["filed"],
        "sources": ["SEC XBRL", "Yahoo Finance"],
        "status": "unavailable",
    }
    if currency != "USD" or annual.empty:
        return {**result, "error": "USD annual balance sheet required"}
    provider_date = annual.columns.max().date().isoformat()
    result["yahoo_date"] = provider_date
    # Apple's fiscal year ends on the last Saturday of September.
    # Yahoo also labels this instant as Sep 30. Do not generalize to other issuers.
    from datetime import date as calendar_date

    end = calendar_date.fromisoformat(date)
    apple_period = (
        ticker == "AAPL"
        and provider_date == f"{end.year}-09-30"
        and end.month == 9
        and end.day >= 24
        and end.weekday() == 5
    )
    if provider_date != date and not apple_period:
        return {**result, "error": "Latest annual periods differ"}
    comparisons = {}
    for key, label in FIELDS.items():
        if key not in sec["values"] or label not in annual.index:
            return {**result, "error": "Missing balance sheet field"}
        value = float(annual.loc[label, annual.columns.max()])
        reported = sec["values"][key]
        if not all(map(math.isfinite, [reported, value])):
            return {**result, "error": "Non-finite balance sheet field"}
        comparisons[key] = {
            "sec": reported,
            "yahoo": value,
            "difference": value - reported,
            "matches": math.isclose(value, reported, rel_tol=0, abs_tol=1),
        }
    matched = all(row["matches"] for row in comparisons.values())
    return {
        **result,
        "currency": currency,
        "fields": comparisons,
        "status": "matched" if matched else "mismatch",
    }


def check_statement(ticker):
    if ticker not in get_company_tickers():
        return {"status": "unavailable", "error": "No SEC mapping for ticker"}
    try:
        sec = sec_balance(ticker)
        company = yf.Ticker(ticker)
        return {
            "ticker": ticker,
            **reconcile(
                sec,
                company.balance_sheet,
                company.info.get("financialCurrency"),
                ticker,
            ),
        }
    except Exception as exc:
        return {"status": "unavailable", "error": type(exc).__name__}
