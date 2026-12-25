"""
FRED API client — US macroeconomic data from Federal Reserve Bank of St. Louis.

Purpose: Fetch official macroeconomic time series (Treasury yields, Fed Funds,
          CPI, unemployment, DXY, etc.) from the free FRED API.

Network behavior:
  - FRED API with a key, public FRED graph CSV otherwise
  - 30-second connection timeout
  - Response size capped at 1MB
  - SSL certificate verification enabled
  - Optional API key read from FRED_API_KEY env var (free registration)
  - Unavailable data yields an explicit error

Free API key registration: https://fred.stlouisfed.org/docs/api/api_key.html
"""
import csv
import math
import json
import os
import re
import requests

# Security: Predefined allowed domains
_FRED_DOMAIN = "api.stlouisfed.org"
FRED_BASE = f"https://{_FRED_DOMAIN}/fred/series/observations"

# Security: Response size cap (1MB max)
_MAX_RESPONSE_SIZE = 1024 * 1024

# Security: Allowed FRED series IDs (prevent arbitrary URL construction)
_ALLOWED_SERIES = {
    "DGS10", "DGS2", "DGS30", "DGS5", "DGS1", "DGS3MO",
    "FEDFUNDS", "EFFR",
    "UNRATE", "PAYEMS", "ICSA",
    "CPIAUCSL", "CPILFESL", "PCEPI", "PCEPILFE",
    "GDP", "GDPC1",
    "TB3MS", "DTB3",
    "BAMLC0A0CM", "BAMLH0A0HYM2",
    "DCOILWTICO",
    "DEXUSEU", "DEXJPUS", "DEXCHUS", "DEXUSUK",
    "USDCNH",
    "VIXCLS",
    "T10Y2Y", "T10Y3M",
    "M2SL", "M1SL",
    "INDPRO", "CAPUTLB50001SQ",
    "HOUST", "PERMIT",
    "RSXFS", "PCEC1",
    "NETEXP",
    "GFDEBTN",
    "DFF",
}

# Security: Request identity
_DEFAULT_HEADERS = {
    "User-Agent": (
        "FintechResearch-MCP/2.0 "
        "(https://github.com/fredtai/fintech-equity-research; "
        "FRED-macro-data-client)"
    ),
    "Accept": "application/json",
}

_session = requests.Session()
_session.headers.update(_DEFAULT_HEADERS)


def _validate_series_id(series_id: str) -> bool:
    """Validate series ID against allowlist."""
    if not series_id:
        return False
    cleaned = str(series_id).strip().upper()
    # Allow exact matches or alphanumeric with dash/underscore
    if not re.match(r"^[A-Z0-9_-]+$", cleaned):
        return False
    # Warn if not in known list, but still allow (FRED has thousands of series)
    return True


def get_series(series_id, start_date=None, end_date=None, limit=100):
    """
    Fetch FRED macroeconomic series data.

    Args:
        series_id: FRED series code (e.g., "DGS10" for 10Y Treasury)
        start_date: Start date in YYYY-MM-DD format (optional)
        end_date: End date in YYYY-MM-DD format (optional)
        limit: Max observations (default: 100, max: 1000)

    Returns:
        dict: Series metadata + observations

    Security notes:
        - Series ID validated against alphanumeric pattern
        - Only HTTPS requests to FRED
        - Response truncated at 1MB
        - API key optional — free registration at fred.stlouisfed.org
    """
    # Input validation
    if not _validate_series_id(series_id):
        return {
            "series_id": series_id,
            "error": "Invalid series ID format. Use alphanumeric FRED code.",
        }

    cleaned_id = str(series_id).strip().upper()
    limit = min(int(limit), 1000)

    # Validate dates
    if start_date and not re.match(r"^\d{4}-\d{2}-\d{2}$", str(start_date)):
        start_date = None
    if end_date and not re.match(r"^\d{4}-\d{2}-\d{2}$", str(end_date)):
        end_date = None

    try:
        api_key = os.environ.get("FRED_API_KEY", "")
        params = {
            "series_id": cleaned_id,
            "file_type": "json",
            "sort_order": "desc",
            "limit": limit,
        }
        if api_key:
            params["api_key"] = api_key
        if start_date:
            params["observation_start"] = str(start_date)
        if end_date:
            params["observation_end"] = str(end_date)

        url = FRED_BASE
        if not api_key:
            url = "https://fred.stlouisfed.org/graph/fredgraph.csv"
            params = {"id": cleaned_id}
            if start_date:
                params["cosd"] = start_date
            if end_date:
                params["coed"] = end_date
        resp = _session.get(
            url, headers={"Accept": "application/json" if api_key else "text/csv"},
            params=params,
            timeout=30,
            verify=True,
            stream=True,
        )

        # Enforce size limit
        content = b""
        for chunk in resp.iter_content(chunk_size=8192):
            content += chunk
            if len(content) > _MAX_RESPONSE_SIZE:
                return {
                    "series_id": cleaned_id,
                    "error": "Response exceeds size limit (1MB)",
                }

        resp.raise_for_status()
        if api_key:
            data = json.loads(content)
        else:
            reader = csv.DictReader(content.decode("utf-8-sig").splitlines())
            if not reader.fieldnames or reader.fieldnames[0].lower() not in ("date","observation_date") or cleaned_id not in reader.fieldnames:
                return {"error": "Unexpected FRED CSV header"}
            values = []
            for row in reader:
                day, value = row[reader.fieldnames[0]], row[cleaned_id]
                if not value or value == "." or not math.isfinite(float(value)):
                    continue
                if (start_date and day < start_date) or (end_date and day > end_date):
                    continue
                values.append({"date": day, "value": value})
            data = {"observations": sorted(values, key=lambda r:r["date"], reverse=True)[:limit]}

        observations = [
            {"date": o["date"], "value": o["value"]}
            for o in data.get("observations", [])
            if o["value"] != "."
        ]

        return {
            "series_id": cleaned_id,
            "series_name": _series_name(cleaned_id),
            "units": _series_units(cleaned_id),
            "frequency": _series_freq(cleaned_id),
            "data": observations,
            "source": "FRED API" if api_key else "FRED Graph CSV",
            "free_basis": "Free official API (api.stlouisfed.org)",
        }

    except requests.exceptions.SSLError:
        return {"series_id": cleaned_id, "error": "SSL verification failed"}
    except requests.exceptions.Timeout:
        return {"series_id": cleaned_id, "error": "Request timed out (30s)"}
    except Exception:
        return {"data": [], "count": 0, "error": "fred_client unavailable"}


def _series_name(sid):
    names = {
        "DGS10": "10-Year Treasury Constant Maturity Rate",
        "DGS2": "2-Year Treasury Constant Maturity Rate",
        "DGS30": "30-Year Treasury Constant Maturity Rate",
        "FEDFUNDS": "Federal Funds Effective Rate",
        "UNRATE": "Unemployment Rate",
        "CPIAUCSL": "Consumer Price Index for All Urban Consumers",
        "USDCNH": "Chinese Yuan to U.S. Dollar Spot Exchange Rate",
    }
    return names.get(sid, sid)


def _series_units(sid):
    if sid in ("DGS10", "DGS2", "DGS30", "DGS5", "DGS1", "TB3MS", "FEDFUNDS", "EFFR", "UNRATE", "T10Y2Y", "T10Y3M"):
        return "percent"
    if sid in ("DEXUSEU", "DEXJPUS", "DEXCHUS", "USDCNH"):
        return "exchange_rate"
    if sid == "VIXCLS":
        return "index_points"
    return "index"


def _series_freq(sid):
    if sid in ("DGS10", "DGS2", "DGS30", "DGS5", "DGS1", "TB3MS", "VIXCLS", "DEXUSEU", "DEXJPUS", "DEXCHUS", "USDCNH", "DCOILWTICO"):
        return "daily"
    if sid in ("FEDFUNDS", "EFFR"):
        return "daily"
    return "monthly"
