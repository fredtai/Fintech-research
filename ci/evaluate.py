"""Score the ordered research plan independently of generated answers."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.planner import plan

CASES = ROOT / "tests/cases"


def cases(source=None, group="financebench"):
    if source:
        questions = {
            r["financebench_id"]: r["question"]
            for r in map(json.loads, Path(source).read_text().splitlines())
        }
        for line in (CASES / (group + ".tsv")).read_text().splitlines():
            key, expected = line.split("\t")
            yield key, questions[key], expected.split(), None
    else:
        for i, line in enumerate((CASES / "routes.tsv").read_text().splitlines()):
            if not line or line.startswith("#"):
                continue
            query, expected, tickers = line.split("\t")
            yield (
                str(i),
                query,
                expected.split() if expected != "-" else [],
                tickers.split() if tickers != "-" else [],
            )


def evaluate(rows):
    n = tp = pred = gold = exact = multi = ordered = instruments = 0
    errors = []
    for key, query, expected, tickers in rows:
        ctx = None
        for turn in query.split("|"):
            ctx = plan(turn, ctx)["context"]
        actual = ctx["intents"]
        n += 1
        tp += len(set(actual) & set(expected))
        pred += len(actual)
        gold += len(expected)
        exact += actual == expected
        if len(expected) > 1:
            multi += 1
            ordered += actual == expected
        right = tickers is None or ctx["tickers"] == tickers
        instruments += tickers is not None and right
        if not right or actual != expected:
            errors.append((key, actual, ctx["tickers"]))
    return dict(
        count=n,
        precision=tp / max(pred, 1),
        recall=tp / max(gold, 1),
        exact=exact / n,
        compound=ordered / multi if multi else None,
        multi=multi,
        tickers=instruments / n if instruments else None,
        errors=errors,
    )


if __name__ == "__main__":
    score = evaluate(cases(*sys.argv[1:]))
    print(json.dumps(score, ensure_ascii=False))
    if len(sys.argv) == 1 and score["errors"]:
        raise SystemExit(1)
