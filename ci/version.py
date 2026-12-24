"""Read or advance the release version in the skill manifest."""
import argparse
import re
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "SKILL.md"
VERSION = re.compile(r"^version: ((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))$", re.M)


def version(text):
    header = text.split("---\n", 2)
    if len(header) != 3 or header[0] or len(matches := VERSION.findall(header[1])) != 1:
        raise ValueError("Expected a single X.Y.Z version in SKILL.md front matter")
    return matches[0]


def bump(current, level):
    parts = list(map(int, current.split(".")))
    index = ("major", "minor", "patch").index(level)
    parts[index] += 1
    parts[index + 1:] = [0] * (2 - index)
    return ".".join(map(str, parts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bump", choices=["major", "minor", "patch"])
    args = parser.parse_args()
    text = MANIFEST.read_text()
    current = version(text)
    if args.bump:
        current = bump(current, args.bump)
        MANIFEST.write_text(VERSION.sub(f"version: {current}", text, count=1))
    print(f"v{current}")
