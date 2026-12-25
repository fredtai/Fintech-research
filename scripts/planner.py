"""Deterministic multilingual planning for local agents and offline evaluation."""

import json
import re
import unicodedata
from pathlib import Path

from scripts.industry import METRICS, SECTORS

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config/intents.json").read_text())
RULES = CONFIG["intents"]


def build_index():
    tags = []
    for category, items in (
        ("intent", RULES),
        ("metric", METRICS),
        ("industry", SECTORS),
        ("model", CONFIG["models"]),
        ("entity", CONFIG["entities"]),
    ):
        for key, definition in items.items():
            terms = (
                definition
                if isinstance(definition, list)
                else definition.get("terms", definition.get("aliases"))
            )
            for term in terms:
                tags.append((category, key, term.casefold()))
    return sorted(tags, key=lambda x: -len(x[2]))


INDEX = build_index()


def pattern(term):
    left = r"(?<![a-z0-9])" if term[0].isascii() and term[0].isalnum() else ""
    right = r"(?![a-z0-9])" if term[-1].isascii() and term[-1].isalnum() else ""
    return left + re.escape(term) + right


TAGS = {term: (kind, key) for kind, key, term in INDEX}


def compile_terms():
    # Avoid testing every alias at every offset. Preserve longest-first order in each bucket.
    groups = {}
    for term in TAGS:
        groups.setdefault(term[0], []).append(pattern(term))
    return {key: re.compile("|".join(terms)) for key, terms in groups.items()}


BY_INITIAL = compile_terms()


def matches_in(clause):
    pos = 0
    while pos < len(clause):
        matcher = BY_INITIAL.get(clause[pos])
        hit = matcher.match(clause, pos) if matcher else None
        if hit:
            yield hit
            pos = hit.end()
        else:
            pos += 1


NEGATION = re.compile(
    r"(?:不必|不用|不要|别做|別做|无需|不做|不看|排除|跳过|不需要|別算|不必做|别算|不算|暂不|不(?=估值|跟踪|比较)|\b(?:without|exclude|skip|no|not)\b)"
)


STOP = {word.upper() for _, _, word in INDEX}
STOP.update(
    "DPO COGS AR I A WE ON VS UK THE THIS THAT WITH AT WHY NOT LOOK USE HOW BUY YOU ME IT FIND SHOW FROM THEN BUT JUST LET DO WHAT NOW AI CEO EU SEC GAAP IFRS EPS PE P B AH HKEX H SH SZ BJ HKD CN US HK CN USD HKD CNY FY TTM YOY QOQ AND OR THE FOR IS TO IN ETF EPS EBIT EBITDA ESG CEO IPO".split()
)


def tickers(text):
    # Keep filing suffixes and accounting abbreviations out of the issuer list.
    text = re.sub(
        r"(?<![a-z0-9])(?:10-[kq]|8-k|20-f|6-k|p/affo|ev/ebitda|cfo/ni|r&d|p&l)(?![a-z0-9])",
        lambda m: " " * len(m.group()),
        text,
        flags=re.I,
    )
    text = re.sub(
        r"(?<=\d)\.(hk|ss|sh|sz|bj)\b",
        lambda m: m.group().upper(),
        text,
        flags=re.I | re.ASCII,
    )
    text = re.sub(
        r"(?<![A-Za-z])(?:aapl|msft|nvda|tsla|jpm|amzn|googl|baba)(?![A-Za-z])",
        lambda m: m.group().upper(),
        text,
        flags=re.I,
    )
    matches = re.finditer(
        r"(?<![A-Za-z0-9])(?:\d{4,5}\.HK|\d{6}\.(?:SS|SH|SZ|BJ)|[A-Z]{1,5}(?:\.[A-Z])?)(?![A-Za-z0-9])",
        text,
    )
    positions = {}
    for m in matches:
        if m.group() not in STOP:
            positions.setdefault(m.group().replace(".SH", ".SS"), m.start())
    return positions


def plan(query, context=None):
    """Return ordered, evidence-backed tasks, input slots, blockers and reusable tools."""
    if not isinstance(query, str) or not query.strip() or len(query) > 3000:
        raise ValueError("Expected 1–3000 characters")
    previous = context or {}
    if not isinstance(previous, dict) or any(
        not isinstance(v, list) or not all(isinstance(x, str) for x in v)
        for v in previous.values()
    ):
        raise ValueError("Expected planner context with lists of strings")
    text = unicodedata.normalize("NFKC", query)
    clauses = re.split(
        r"[,;。！？!?\n]|然后|但是|而是|改为|再看|\b(?:but|then|instead)\b",
        text,
        flags=re.I,
    )
    found = {name: {} for name in ("intent", "metric", "industry", "model", "entity")}
    excluded = set()
    positions = tickers(text)
    offset = 0
    for order, part in enumerate(clauses):
        start = text.index(part, offset)
        offset = start + len(part)
        clause = part.casefold()
        for hit in matches_in(clause):
            term = hit.group()
            kind, key = TAGS[term]
            prefix = clause[: hit.start()]
            if (
                NEGATION.search(prefix[-12:])
                or (prefix.endswith("不") and kind in ("intent", "model"))
            ) and "只看" not in prefix[-4:]:
                excluded.add(key)
                continue
            if kind == "entity":
                pos = start + hit.start()
                positions[key] = min(positions.get(key, pos), pos)
            found[kind].setdefault(key, []).append((order, hit.start(), term))

    def ordered(slot):
        return sorted(found[slot], key=lambda key: min(found[slot][key]))

    # Keep mentions in source order even when names and symbols are mixed.
    entities = sorted(positions, key=positions.get)
    periods = re.findall(
        r"FY\s*\d{2}(?!\d)|(?:FY\s*)?20\d\d(?:年|\s*Q[1-4])?|TTM|最近[一二三四五六七八九十0-9]+年|去年|今年|上季度",
        text,
        re.I,
    )
    follow = bool(
        re.search(
            r"它|该公司|同样|继续|上述|这[几两]家|再看|再做|再算|换成|那.*呢|\b(?:it|them|same|also|instead)\b",
            text,
            re.I,
        )
    )
    prior = previous.get("tickers", [])
    referent = re.search(
        r"前者|后者|第一家|第二家|最后一家|\b(?:former|latter)\b", text, re.I
    )
    ambiguous = False
    if referent and not entities:
        term = referent.group().casefold()
        if (
            term in {"前者", "后者", "former", "latter"}
            and len(prior) != 2
            or len(prior) < (2 if term == "第二家" else 1)
        ):
            ambiguous = True
        else:
            index = (
                0
                if term in {"前者", "第一家", "former"}
                else 1
                if term == "第二家"
                else -1
            )
            entities = [prior[index]]
        follow = True
    add = re.search(r"再加上|加入对比|也加进来|一起比|\badd\b", text, re.I)
    edit_period = bool(
        periods and re.search(r"改为|改成|换到|那.*呢|instead|what about", text, re.I)
    )
    if add and prior:
        entities = list(dict.fromkeys(prior + entities))
    repeat = bool(add or edit_period or re.search(r"同样|same|换成", text, re.I))
    follow = (
        follow
        or repeat
        or bool(re.search(r"^(再|接着|继续|只看|还要|也|并|那|接下來)", text))
    )
    if ambiguous:
        entities = []
    if follow and not entities and not ambiguous:
        entities = prior
    if follow and not periods and (entities == prior or repeat or referent):
        periods = previous.get("periods", [])
    requested = ordered("intent")
    if (
        "verify" in requested
        and "earnings" not in requested
        and "earnings" not in excluded
        and re.search(r"\bfilings\b", text, re.I)
    ):
        requested.append("earnings")
    if "value" in excluded:
        requested = [k for k in requested if k != "value"]
    metrics = ordered("metric")
    models = [] if "value" in excluded else ordered("model")
    industries = ordered("industry")
    if follow and not industries and entities == previous.get("tickers"):
        industries = previous.get("industries", [])
    if not industries and metrics:
        inferred = [
            name
            for name, spec in SECTORS.items()
            if set(metrics) <= set(spec["metrics"])
        ]
        if len(inferred) == 1:
            industries = inferred
    if follow and not metrics and (repeat or "同一" in text):
        metrics = [k for k in previous.get("metrics", []) if k not in excluded]
    if not requested and repeat:
        requested = [
            k for k in previous.get("intents", []) if k in RULES and k not in excluded
        ]
    # A historical comparison of one company is a financial question.
    peer_hits = found["intent"].get("peers", [])
    generic = {"对比", "比较", "比較", "對比", "compare", "vs"}
    time_series = len(set(periods)) > 1 or re.search(
        r"同比|环比|历年|历史|趋势|year.over.year|trend", text, re.I
    )
    if (
        len(entities) == 1
        and time_series
        and peer_hits
        and all(t in generic for _, _, t in peer_hits)
    ):
        requested.remove("peers")
        if "earnings" not in requested and "earnings" not in excluded and not models:
            requested.append("earnings")
    if metrics and "peers" not in requested and "peers" not in excluded:
        slot = (
            "earnings" if len(entities) == 1 and (periods or time_series) else "peers"
        )
        if slot not in requested and slot not in excluded:
            requested.append(slot)
    if models and "value" not in requested and "value" not in excluded:
        requested.append("value")
    if (
        not models
        and follow
        and repeat
        and "value" in requested
        and "value" not in excluded
    ):
        models = [k for k in previous.get("models", []) if k not in excluded]
    if (
        "business" in requested
        and len(requested) > 1
        and all(
            word in ("分析", "analyze", "analyse")
            for _, _, word in found["intent"].get("business", [])
        )
    ):
        requested.remove("business")
    if (
        not requested
        and not excluded
        and entities
        and re.search("研究|了解|拆解|解读", text)
    ):
        requested = ["business"]
    tasks = []
    selected = set(requested)
    while requested:
        ready = [
            key
            for key in requested
            if not set(RULES[key]["after"]).intersection(requested)
        ]
        if not ready:
            raise ValueError("Cycle in route dependencies")
        for key in ready:
            spec = RULES[key]
            tools = spec["tools"][:]
            if key == "verify" and any(
                t.endswith((".HK", ".SZ", ".SS", ".BJ")) for t in entities
            ):
                tools = [
                    "get_hkex_disclosures"
                    if t.endswith(".HK")
                    else "issuer_report"
                    if t.endswith((".SS", ".SZ", ".BJ"))
                    else "cross_check_financials"
                    for t in entities
                ]
                if any(t.endswith((".SS", ".SZ")) for t in entities):
                    tools.append("cross_check_financials")
            if (
                key == "peers"
                and time_series
                and set(metrics) & {"gross_margin", "operating_margin", "capex_ratio"}
            ):
                from scripts.universe import SECURITIES

                if (
                    len(entities) == 1
                    and set(metrics)
                    <= {"gross_margin", "operating_margin", "capex_ratio"}
                    and any(
                        row["ticker"] == entities[0]
                        and row["industry"] == "auto"
                        and row["market"] in ("CN", "US")
                        for row in SECURITIES
                    )
                ):
                    tools = ["peer_universe", "benchmark_history"]
            if key == "value" and set(models) & {"justified_pb", "ev_ebitda", "p_affo"}:
                tools = ["industry_valuation"]
            if (
                key == "value"
                and not models
                and set(industries) & {"bank", "insurance", "reit"}
            ):
                tools = ["industry_valuation"]
            if key == "verify" and re.search(
                "修订|版本|重述|revisions|restatement", text, re.I
            ):
                tools.append("statement_versions")
            if key == "value" and "ddm" in models:
                tools = ["industry_valuation"]
            if key == "value" and re.search("回测|backtest", text, re.I):
                tools.append("valuation_backtest")
            dependencies = [k for k in spec["after"] if k in selected]
            evidence = [word for _, _, word in found["intent"].get(key, [])]
            implied = (
                found["metric"]
                if key == "peers" or (key == "earnings" and "peers" not in selected)
                else found["model"]
                if key == "value"
                else {}
            )
            evidence.extend(
                word for matches in implied.values() for _, _, word in matches
            )
            tasks.append(
                {
                    "id": key,
                    "command": "/" + spec["command"],
                    "skill": spec["skill"],
                    "after": dependencies,
                    "tools": list(dict.fromkeys(tools)),
                    "evidence": evidence,
                }
            )
            requested.remove(key)
    missing = ["which_issuer"] if ambiguous else []
    if (
        ("verify" in selected or "events" in selected)
        and not entities
        and "screen" not in selected
    ):
        missing.append("ticker")
    if not tasks:
        missing.append("research_goal")
    if "preview" in selected and "earnings" in selected and len(periods) < 2:
        missing.append("pre_or_post_earnings")
    if (
        not entities
        and selected.intersection(
            {
                "business",
                "earnings",
                "preview",
                "verify",
                "cash",
                "forensics",
                "value",
                "management",
                "watch",
                "thesis",
                "peers",
            }
        )
        and "screen" not in selected
        and not ("peers" in selected and industries)
    ):
        missing.append("ticker")
    stages = {}
    for task in tasks:
        stages[task["id"]] = 1 + max((stages[d] for d in task["after"]), default=0)
    slots = {
        "tickers": entities,
        "periods": periods,
        "metrics": metrics,
        "industries": industries,
        "models": models,
        "intents": [task["id"] for task in tasks],
    }
    return {
        "version": CONFIG["version"],
        "context": slots,
        "tasks": tasks,
        "stages": [
            [k for k, v in stages.items() if v == stage]
            for stage in sorted(set(stages.values()))
        ],
        "excluded": sorted(excluded),
        "clarify": list(dict.fromkeys(missing)),
        "tools": list(dict.fromkeys(t for task in tasks for t in task["tools"])),
    }


if __name__ == "__main__":
    import sys

    print(json.dumps(plan(" ".join(sys.argv[1:])), ensure_ascii=False, indent=2))
