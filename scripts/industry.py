"""Comparable-company statistics. No network, defaults or inferred peer observations."""

import json
import math
from datetime import date
from pathlib import Path
from statistics import median, quantiles

CATALOG = json.loads(
    (Path(__file__).resolve().parents[1] / "config/industries.json").read_text()
)
SECTORS = CATALOG["industries"]
METRICS = CATALOG["metrics"]


def resolve(market, standard, code):
    row = dict(market=market, standard=standard, code=code)
    if standard not in CATALOG["markets"].get(market, []):
        raise ValueError("Unsupported market or classification system")
    code = str(row.get("code", "")).strip().casefold()
    matches = [
        key
        for key, item in SECTORS.items()
        if code in [label.casefold() for label in item["codes"][standard]]
    ]
    if len(matches) != 1:
        raise ValueError("Unmapped or ambiguous industry")
    industry = matches[0]
    entry = SECTORS[industry]
    return {
        **row,
        "industry": industry,
        "name": entry["name"],
        "model": entry["model"],
        "metrics": entry["metrics"],
        "mapping_version": CATALOG["version"],
        "requires_segment_review": standard != "GICS",
    }


def classify(row):
    standard = row.get("standard")
    industry = resolve(row.get("market"), standard, row.get("code"))["industry"]
    # Broad source codes cannot prove the issuer's actual business mix.
    if row.get("industry", industry) != industry:
        raise ValueError("Conflicting industry")
    if standard != "GICS" and (
        row.get("industry") != industry or not row.get("classification_source")
    ):
        raise ValueError("Confirm business segment and provide a classification source")
    return industry


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def ratio(values, metric):
    spec = METRICS[metric]
    a, b = values.get(spec["numerator"]), values.get(spec["denominator"])
    if not number(a) or not number(b) or b <= 0:
        return None
    result = a / b * {"%": 100, "days": 365}.get(spec["unit"], 1)
    return result if math.isfinite(result) else None


def validate(row):
    if (
        not isinstance(row, dict)
        or row.get("mock")
        or row.get("error")
        or row.get("verification") == "mismatch"
    ):
        raise ValueError("Unavailable or synthetic observation")
    for field in (
        "issuer",
        "ticker",
        "currency",
        "source",
        "accounting",
        "period_end",
        "basis",
    ):
        if not isinstance(row.get(field), str) or not row[field].strip():
            raise ValueError(f"Missing {field}")
    if row["basis"] not in ("FY", "TTM") or not isinstance(row.get("values"), dict):
        raise ValueError("Expected FY or TTM values")
    return classify(row), date.fromisoformat(row["period_end"])


def benchmark(target, peers, metrics=None):
    """Compare a target against distinct other issuers using dimensionless ratios."""
    sector, end = validate(target)
    allowed = SECTORS[sector]["metrics"]
    requested = metrics or allowed
    if not isinstance(requested, list) or not set(requested) <= set(allowed):
        raise ValueError(f"Metrics for {sector}: {', '.join(allowed)}")
    accepted, excluded = [], []
    listings = {target["ticker"].upper()}
    seen = {target["issuer"].strip().casefold()}
    for i, row in enumerate(peers):
        try:
            group, period = validate(row)
            issuer = row["issuer"].strip().casefold()
            if target.get("segment") != row.get("segment"):
                raise ValueError("Different operating segments")
            if group != sector:
                raise ValueError("Different industry")
            if row["basis"] != target["basis"] or abs((end - period).days) > 31:
                raise ValueError("Different reporting window")
            if row["accounting"] != target["accounting"]:
                if not (
                    row.get("aligned_basis")
                    and row.get("aligned_basis") == target.get("aligned_basis")
                    and row.get("adjustment_note")
                    and target.get("adjustment_note")
                ):
                    raise ValueError("Unreconciled accounting standards")
            if issuer in seen or row["ticker"].upper() in listings:
                raise ValueError("Duplicate issuer or target")
            seen.add(issuer)
            listings.add(row["ticker"].upper())
            accepted.append(row)
        except (ValueError, TypeError) as exc:
            excluded.append({"index": i, "reason": str(exc)})
    results = {}
    for key in requested:
        spec = METRICS[key]
        value = ratio(target["values"], key)
        observations = {row["ticker"]: ratio(row["values"], key) for row in accepted}
        # Price multiples require a common market close, separately from the fiscal date.
        if key in ("pb", "p_affo", "ev_ebitda"):
            for row in accepted:
                if not target.get("price_date") or target["price_date"] != row.get(
                    "price_date"
                ):
                    observations[row["ticker"]] = None
            if not target.get("price_date"):
                value = None
        valid = [v for v in observations.values() if v is not None]
        item = {
            "unit": spec["unit"],
            "direction": spec["direction"],
            "target": value,
            "n": len(valid),
            "observations": observations,
            "numerator": spec["numerator"],
            "denominator": spec["denominator"],
        }
        if len(valid) < 3:
            item["status"] = "insufficient_peers"
        else:
            q1, mid, q3 = quantiles(valid, n=4, method="inclusive")
            item.update(
                q1=q1,
                median=mid,
                q3=q3,
                status="missing_target" if value is None else "ok",
            )
            if value is not None:
                item["delta"] = value - median(valid)
                item["percentile"] = (
                    100
                    * sum((x < value) + 0.5 * (x == value) for x in valid)
                    / len(valid)
                )
        results[key] = item
    return {
        "industry": sector,
        "model": SECTORS[sector]["model"],
        "metrics": results,
        "excluded": excluded,
        "members": [
            {k: v for k, v in row.items() if k != "values"}
            for row in [target, *accepted]
        ],
    }


def sector_value(industry, inputs):
    """A model selection, not a market multiple or an investment recommendation."""
    if inputs.get("mock") or inputs.get("error"):
        raise ValueError("Unavailable inputs")
    if industry not in SECTORS:
        raise ValueError("Unsupported industry")
    model = SECTORS[industry]["model"]

    def require(key, positive=True):
        value = inputs.get(key)
        if not number(value) or (positive and value <= 0):
            raise ValueError("Invalid " + key)
        return value

    if inputs.get("model", model) not in (model, "ddm"):
        raise ValueError("Model unavailable for this sector")
    if inputs.get("model") == "ddm":
        if industry not in ("bank", "insurance"):
            raise ValueError("DDM requires bank or insurance")
        growth = require("growth", False)
        rate = require("cost_of_equity")
        if not -1 < growth < rate:
            raise ValueError("Invalid perpetual growth")
        model = "ddm"
        multiple = (1 + growth) / (rate - growth)
        value = multiple * require("dividend_per_share")
    elif model == "justified_pb":
        roe, coe, g = (
            require("roe"),
            require("cost_of_equity"),
            require("growth", False),
        )
        if not -1 < g < min(roe, coe):
            raise ValueError("Stable growth must be below ROE and cost of equity")
        multiple = (roe - g) / (coe - g)
        value = multiple * require("book_per_share")
    else:
        multiple = require("peer_multiple")
        if model == "p_affo":
            value = multiple * require("affo_per_share")
        else:
            value = (
                multiple * require("ebitda") - require("net_debt", False)
            ) / require("shares")
    if not number(value) or value <= 0:
        raise ValueError("No positive implied equity value")
    return {
        "industry": industry,
        "model": model,
        "multiple": multiple,
        "per_share": value,
    }
