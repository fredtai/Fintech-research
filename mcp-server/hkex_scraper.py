"""HKEXnews issuer lookup and disclosure search on the official search host."""

from datetime import date, timedelta
from html import unescape
import json
import re
import time
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

_BASE = "https://www1.hkexnews.hk"
_session = requests.Session()
_session.headers.update(
    {
        "User-Agent": "FintechResearch/3 https://github.com/fredtai/fintech-equity-research",
        "Referer": _BASE + "/search/titlesearch.xhtml?lang=en",
    }
)


def _get(path, params):
    with _session.get(_BASE + path, params=params, timeout=20, stream=True) as resp:
        resp.raise_for_status()
        data = bytearray()
        for chunk in resp.iter_content(chunk_size=8192):
            data.extend(chunk)
            if len(data) > 2 * 1024 * 1024:
                raise ValueError("Response too large")
        return data.decode("utf-8-sig").strip()


def search_disclosures(stock_code, category="announcements", since=None, limit=5):
    """Search a specific HKEX issuer, defaulting to the last 31 calendar days."""
    empty = {"announcements": [], "count": 0}
    if not re.fullmatch(r"[0-9]{4,5}", stock_code):
        return {**empty, "error": "Expected 4-5 digits"}
    code = stock_code.zfill(5)
    today = date.today()
    try:
        start = date.fromisoformat(since) if since else today - timedelta(days=30)
        raw = _get(
            "/search/prefix.do",
            {
                "callback": "callback",
                "lang": "EN",
                "type": "A",
                "name": code,
                "market": "SEHK",
            },
        )
        payload = json.loads(raw[raw.index("{") : raw.rindex("}") + 1])
        issuer = next(
            item for item in payload["stockInfo"] if str(item["code"]).zfill(5) == code
        )
        time.sleep(2)
        response = json.loads(
            _get(
                "/search/titleSearchServlet.do",
                {
                    "sortDir": "0",
                    "sortByOptions": "DateTime",
                    "category": "0",
                    "market": "SEHK",
                    "stockId": issuer["stockId"],
                    "documentType": "-1",
                    "fromDate": start.strftime("%Y%m%d"),
                    "toDate": today.strftime("%Y%m%d"),
                    "title": "",
                    "searchType": "0",
                    "language": "EN",
                    "t1code": "-1",
                    "t2code": "-2",
                    "rowRange": "25",
                },
            )
        )
        rows = response["result"]
        if isinstance(rows, str):
            rows = json.loads(rows)
        announcements = []
        for row in rows:
            codes = re.findall(r"\b\d{4,5}\b", str(row["STOCK_CODE"]))
            if code not in [c.zfill(5) for c in codes]:
                continue
            url = urljoin(_BASE, row["FILE_LINK"])
            if (
                urlsplit(url).netloc != "www1.hkexnews.hk"
                or urlsplit(url).scheme != "https"
            ):
                continue
            announcements.append(
                {
                    "date": BeautifulSoup(row["DATE_TIME"], "html.parser").get_text(
                        " ", strip=True
                    ),
                    "title": unescape(row["TITLE"]),
                    "category": row.get("LONG_TEXT", category),
                    "pdf_url": url,
                    "stock_code": stock_code,
                }
            )
            if len(announcements) >= min(limit, 20):
                break
        return {"announcements": announcements, "count": len(announcements)}
    except Exception as exc:
        return {**empty, "error": f"HKEX unavailable ({type(exc).__name__})"}
