"""Fiscal-year balance controls for explicitly supported issuers and markets."""

import json
import math
import re
from io import BytesIO

import requests
import yfinance as yf
from pypdf import PdfReader

CN_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
APPLE = {2024: "2024-09-28", 2025: "2025-09-27"}


def download(url, params=None, limit=3 * 1024**2):
    with requests.get(
        url, params=params, timeout=15, stream=True, allow_redirects=False
    ) as r:
        if r.status_code != 200:
            raise ValueError("Source HTTP " + str(r.status_code))
        data = bytearray()
        for block in r.iter_content(65536):
            data.extend(block)
            if len(data) > limit:
                raise ValueError("Statement too large")
        return bytes(data)


def eastmoney(ticker, year):
    if not re.fullmatch(r"(?:6\d{5}\.SS|[03]\d{5}\.SZ)", ticker):
        raise ValueError("Expected Shanghai or Shenzhen A-share ticker")
    code = ticker[:6]
    day = f"{year}-12-31"
    params = dict(
        reportName="RPT_DMSK_FN_BALANCE",
        columns="ALL",
        filter=f"""(SECURITY_CODE="{code}")(REPORT_DATE='{day}')""",
        pageSize=2,
    )
    result = json.loads(download(CN_URL, params))["result"]
    (row,) = result["data"]
    if row["SECURITY_CODE"] != code or row["REPORT_DATE"].split()[0] != day:
        raise ValueError("Source ticker or period mismatch")
    return dict(
        source="Eastmoney",
        url=CN_URL,
        query=params,
        currency="CNY",
        period=day,
        provider_period=day,
        values={
            "Total Assets": row["TOTAL_ASSETS"],
            "Total Equity Gross Minority Interest": row["TOTAL_EQUITY"],
            "Total Liabilities Net Minority Interest": row["TOTAL_LIABILITIES"],
        },
    )


def compare(report, company):
    if company.info.get("financialCurrency") != report["currency"]:
        raise ValueError("Reporting currencies differ")
    frame = company.balance_sheet
    valid = {report["period"], report["provider_period"]}
    (stamp,) = [x for x in frame.columns if x.date().isoformat() in valid]
    fields = {}
    for field, reported in report["values"].items():
        value = float(frame.loc[field, stamp])
        if (
            type(reported) not in (float, int)
            or not math.isfinite(reported)
            or not math.isfinite(value)
        ):
            raise ValueError("Invalid reported number")
        diff = value - reported
        fields[field] = dict(
            reported=reported, yahoo=value, difference=diff, matches=abs(diff) <= 1
        )
    return {
        **report,
        "provider_period": stamp.date().isoformat(),
        "compared_with": "Yahoo Finance",
        "fields": fields,
        "status": "matched"
        if all(f["matches"] for f in fields.values())
        else "mismatch",
    }


def check(ticker, source, year):
    try:
        if type(year) is not int or not 2000 <= year <= 2100:
            raise ValueError("Specify a fiscal year")
        if source == "eastmoney":
            report = eastmoney(ticker, year)
        elif source == "apple" and ticker == "AAPL" and year in APPLE:
            report = apple(year)
        elif source == "microsoft" and ticker == "MSFT" and year in (2024, 2025):
            report = microsoft(year)
        else:
            raise ValueError("Unsupported statement source, issuer or year")
        return {"ticker": ticker, **compare(report, yf.Ticker(ticker))}
    except Exception as exc:
        return {
            "ticker": ticker,
            "source": source,
            "status": "unavailable",
            "error": type(exc).__name__,
        }


def apple(year):
    """Use the two columns of one fixed, unaudited FY25 issuer release."""
    url = "https://www.apple.com/newsroom/pdfs/fy2025-q4/FY25_Q4_Consolidated_Financial_Statements.pdf"
    pdf = PdfReader(BytesIO(download(url, limit=24 * 1024**2)))
    text = " ".join(pdf.pages[1].extract_text().split())
    header = "Apple Inc. CONDENSED CONSOLIDATED BALANCE SHEETS (Unaudited) (In millions, except number of shares, which are reflected in thousands, and par value) September 27, 2025 September 28, 2024 ASSETS:"
    if not text.startswith(header):
        raise ValueError("Unexpected issuer statement header")

    def amount(label):
        (pair,) = re.findall(
            label
            + r" (?:\$ )?(\d{1,3}(?:,\d{3})+) (?:\$ )?(\d{1,3}(?:,\d{3})+)(?= |$)",
            text,
        )
        return int(pair[2025 - year].replace(",", "")) * 1_000_000

    return dict(
        source="Apple FY2025 Q4 unaudited consolidated balance sheets",
        url=url,
        currency="USD",
        period=APPLE[year],
        provider_period=f"{year}-09-30",
        values={
            "Total Assets": amount("Total assets"),
            "Stockholders Equity": amount("Total shareholders’ equity"),
        },
    )


def microsoft(year):
    from bs4 import BeautifulSoup

    url = "https://www.microsoft.com/investor/reports/ar25/index.html"
    doc = BeautifulSoup(download(url), "html.parser", from_encoding="utf-8")
    tables = []
    for table in doc.find_all("table"):
        lines = [
            " ".join(" ".join(row.stripped_strings).split())
            for row in table.find_all("tr")
        ]
        if lines[:3] == ["(In millions)", "June 30, 2025 2024", "Assets"]:
            tables.append(lines)
    (lines,) = tables

    def amount(label):
        (pair,) = [
            m.groups()
            for line in lines
            if (
                m := re.fullmatch(label + r" (?:\$ )?([0-9,]+) (?:\$ )?([0-9,]+)", line)
            )
        ]
        return int(pair[2025 - year].replace(",", "")) * 1000000

    day = f"{year}-06-30"
    return dict(
        source="Microsoft Annual Report 2025",
        url=url,
        currency="USD",
        period=day,
        provider_period=day,
        values={
            "Total Assets": amount("Total assets"),
            "Stockholders Equity": amount("Total stockholders’ equity"),
        },
    )
