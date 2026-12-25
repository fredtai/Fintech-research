"""Generate the hosted routing table and the bilingual metric dictionary."""

from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((root / "config" / (name + ".json")).read_text())


def save(path, content):
    if "--check" in sys.argv:
        if not path.exists() or path.read_text() != content:
            raise SystemExit(f"Stale {path.name}. Run python ci/catalog.py")
    else:
        path.write_text(content)


routes = read("intents")["intents"]
catalog = read("industries")
table = [
    "| Intent | Examples | Command | Skill | After, if requested |",
    "|---|---|---|---|---|",
]
for name, r in routes.items():
    aliases = r["terms"]
    words = list(dict.fromkeys(aliases[:2] + [w for w in aliases if w.isascii()][:2]))
    table.append(
        f"| {name} | {' · '.join(words)} | `/{r['command']}` | `{r['skill']}` | {', '.join(r['after']) or '—'} |"
    )
path = root / "SKILL.md"
text = path.read_text()
a, b = "<!-- routes -->", "<!-- /routes -->"
save(path, text.split(a)[0] + a + "\n" + "\n".join(table) + "\n" + b + text.split(b)[1])
lines = [
    "# 行业映射与公式 · Industry reference",
    "",
    "由 config/industries.json 生成。映射是项目维护的候选集合。适用范围、来源和输入口径见[行业指南](README.md)。",
    "",
    "|行业|ID|US SIC|HK HSICS labels|CN CSRC 2012|CN SW 2021|GICS|Model|Metrics|",
    "|---|---|---|---|---|---|---|---|---|",
]
for key, sector in catalog["industries"].items():
    codes = [
        ", ".join(sector["codes"][k]) or "—"
        for k in ("SIC", "HSICS", "CSRC2012", "SW2021", "GICS")
    ]
    lines.append(
        "| "
        + " | ".join(
            [sector["name"], key, *codes, sector["model"], ", ".join(sector["metrics"])]
        )
        + " |"
    )
lines += [
    "",
    "## 指标字典 · Metrics",
    "",
    "|指标|ID|Formula|Unit|Interpretation|",
    "|---|---|---|---|---|",
]
for key, m in catalog["metrics"].items():
    factor = {"%": " × 100", "days": " × 365"}.get(m["unit"], "")
    lines.append(
        f"| {m['terms'][0]} | {key} | `{m['numerator']} / {m['denominator']}{factor}` | {m['unit']} | {m['direction']} |"
    )
save(root / "docs/industries/catalog.md", "\n".join(lines) + "\n")
