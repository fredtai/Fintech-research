"""Public supplements. Preserve the provider and never imply SEC verification."""

from datetime import date
import math
import re
from urllib.parse import urlsplit

import requests
import yfinance as yf
from sec_client import get_company_tickers, _validate_form_types


def filings(ticker, forms, limit, source):
    cik = get_company_tickers().get(ticker.upper(), {}).get("cik")
    if not cik:
        return {"error": "No CIK mapping", "filings": [], "count": 0}
    allowed = _validate_form_types(forms)
    try:
        rows = []
        if source == "submissions":
            url = f"https://data.sec.gov/submissions/CIK{cik.zfill(10)}.json"
            with requests.get(
                url,
                headers={
                    "User-Agent": "FintechEquityResearch https://github.com/fredtai/fintech-equity-research"
                },
                stream=True,
                timeout=15,
            ) as response:
                response.raise_for_status()
                content = bytearray()
                for block in response.iter_content(65536):
                    content.extend(block)
                    if len(content) > 4 * 1024**2:
                        raise ValueError("Too large")
            import json

            body = json.loads(content)
            if int(body["cik"]) != int(cik):
                raise ValueError("Wrong issuer")
            recent = body["filings"]["recent"]
            for i, form in enumerate(recent["form"]):
                if form not in allowed:
                    continue
                acc = recent["accessionNumber"][i]
                if not re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc):
                    continue
                link = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{acc}-index.htm"
                rows.append(
                    {
                        "form_type": form,
                        "accession_number": acc,
                        "url": link,
                        "filing_date": date.fromisoformat(
                            recent["filingDate"][i]
                        ).isoformat(),
                    }
                )
        else:
            for item in yf.Ticker(ticker).get_sec_filings() or []:
                form = item.get("type") or item.get("formType")
                if form not in allowed:
                    continue
                links = [
                    item.get("edgarUrl"),
                    (item.get("exhibits") or {}).get(form),
                    item.get("url"),
                ]
                for link in filter(None, links):
                    parts = urlsplit(link)
                    if parts.scheme == "https" and parts.netloc in {
                        "www.sec.gov",
                        "sec.gov",
                        "finance.yahoo.com",
                    }:
                        rows.append(
                            {
                                "form_type": form,
                                "url": link,
                                "filing_date": date.fromisoformat(
                                    str(item["date"])
                                ).isoformat(),
                            }
                        )
                        break
                else:
                    rows.append(
                        {
                            "form_type": form,
                            "url": None,
                            "description": item.get("title", ""),
                            "filing_date": date.fromisoformat(
                                str(item["date"])
                            ).isoformat(),
                        }
                    )
        rows.sort(key=lambda r: r["filing_date"], reverse=True)
        rows = rows[: min(limit, 20)]
        return {"source": source, "filings": rows, "count": len(rows)}
    except Exception as exc:
        code = getattr(getattr(exc, "response", None), "status_code", None)
        return {
            "source": source,
            "filings": [],
            "count": 0,
            "error": f"Provider unavailable ({code or type(exc).__name__})",
        }


def financials(ticker):
    """Annual reported values, with no forward filling and no FX conversion."""
    try:
        company = yf.Ticker(ticker)
        currency = company.info.get("financialCurrency")
        if not currency:
            return {"error": "Reporting currency unavailable"}
        tables = [
            (
                company.balance_sheet,
                {
                    "Total Assets": "assets",
                    "Stockholders Equity": "equity",
                    "Total Debt": "debt",
                    "Cash And Cash Equivalents": "cash",
                },
            ),
            (
                company.income_stmt,
                {
                    "Total Revenue": "revenue",
                    "Gross Profit": "gross_profit",
                    "Operating Income": "operating_income",
                    "Net Income": "net_income",
                },
            ),
            (
                company.cashflow,
                {
                    "Operating Cash Flow": "cfo",
                    "Capital Expenditure": "capex",
                    "Free Cash Flow": "fcf",
                },
            ),
        ]
        years = {}
        for frame, fields in tables:
            for stamp in frame.columns:
                for label, field in fields.items():
                    if label not in frame.index:
                        continue
                    number = float(frame.loc[label, stamp])
                    if math.isfinite(number):
                        years.setdefault(stamp.date().isoformat(), {})[field] = number
        if not years:
            return {"error": "No annual statements"}
        return {
            "source": "Yahoo Finance",
            "verification": "single_source",
            "ticker": ticker,
            "currency": currency,
            "annual": [
                {"period_end": day, **years[day]}
                for day in sorted(years, reverse=True)[:5]
            ],
        }
    except Exception:
        return {"error": "Annual statements unavailable"}
