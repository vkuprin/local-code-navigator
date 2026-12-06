# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pyyaml==6.0.2",
# ]
# ///

"""Closed-book filter: ask each navigation question once with no tools at all.

A question the model answers correctly from memory measures what it knows about Saleor,
not how well it navigates, so it is dropped before the runs. Runs `claude -p --tools ""`
inside the plain benchmark image (no MCP, no CLAUDE.md) and scores the answer with the
same rubric as the runs. Writes evals/results/2026-12-nav/closed-book.jsonl.

Usage: uv run --script bench/closed_book.py --env-file <file with the Claude credential>
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import contains_token  # noqa: E402
from score_nav import answer_line  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases-saleor.yaml"
IMAGE = "lcn-nav:f2f4d44"
MODEL = "claude-sonnet-5-5"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", required=True)
    parser.add_argument("--out", type=Path, default=ROOT / "evals" / "results" / "2026-12-nav" / "closed-book.jsonl")
    parser.add_argument("--case", action="append", help="only these case ids; results are appended")
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--image", default=IMAGE)
    parser.add_argument("--codebase", default="Saleor")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in yaml.safe_load(args.cases.read_text()):
        if args.case and case["id"] not in args.case:
            continue
        prompt = (f"Answer from what you already know about the {args.codebase} codebase. You have no tools. "
                  + case["prompt"])
        proc = subprocess.run(
            ["docker", "run", "--rm", "--env-file", args.env_file, args.image,
             "claude", "-p", prompt, "--model", MODEL, "--tools", "", "--output-format", "json"],
            capture_output=True, text=True, timeout=300)
        try:
            answer = json.loads(proc.stdout).get("result") or ""
        except ValueError:
            answer = ""
        line = answer_line(answer)
        want, avoid = case.get("expect_all") or [], case.get("expect_none") or []
        correct = (line is not None and all(contains_token(line, t) for t in want)
                   and not any(contains_token(line, t) for t in avoid))
        rows.append({"case": case["id"], "answered_from_memory": correct, "answer_line": line,
                     "error": None if answer else (proc.stderr or proc.stdout)[-300:]})
        print(f"{case['id']:45s} from memory: {correct}  line: {line!r}"[:200])
    with args.out.open("a" if args.case else "w") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    print(f"{sum(r['answered_from_memory'] for r in rows)} of {len(rows)} answered correctly with no tools")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
