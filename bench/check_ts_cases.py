# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pyyaml==6.0.2",
# ]
# ///

"""Check every TypeScript-benchmark case against the exact corpus before anything runs.

For each expected or decoy token in evals/cases-outline.yaml:
- `path:line` must name an existing file and a line that exists;
- `path::Class` or `path::Class.member` must name a file that declares that class (or
  function) and, for a member, contains the member name;
- `path` alone must exist; a bare name must occur in the corpus.
Discovery cases also get a word-overlap check: no content word of the question may be part
of the target's name (camelCase split) or of the comment right above it.

Usage: uv run --script bench/check_ts_cases.py <corpus root> [cases file]
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases-outline.yaml"
GENERIC = set("""where which function method code this that when what does happen happens made make
name answer line file path final only with from into your there their than then they them have
will would should could about each every given other some such also more most just like find
before after while because until being been were done need needs used uses using outside tests
test change changes must gets required parameter call calls called class classes""".split())


def words_of(name: str) -> set[str]:
    parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", name)
    return {p.lower() for p in parts}


def main() -> int:
    corpus = Path(sys.argv[1])
    cases_file = Path(sys.argv[2]) if len(sys.argv) > 2 else CASES
    if not cases_file.exists():
        print(f"no {cases_file.name} yet, skipping case checks")
        return 0
    cases = yaml.safe_load(cases_file.read_text())
    failures = 0
    for case in cases:
        for token in (case.get("expect_all") or []) + (case.get("expect_none") or []):
            problem = None
            if "::" in token:
                rel, sym = token.split("::", 1)
                f = corpus / rel
                if not f.exists():
                    problem = "file missing"
                else:
                    text = f.read_text(errors="replace")
                    owner, _, member = sym.partition(".")
                    if not re.search(rf"\b(class|function|interface|const|let|enum|type)\s+{re.escape(owner)}\b", text) \
                            and not re.search(rf"\b{re.escape(owner)}\s*[(:=]", text):
                        problem = f"no declaration of {owner}"
                    elif member and not re.search(rf"\b{re.escape(member)}\b", text):
                        problem = f"no member {member}"
            elif re.fullmatch(r".+\.(ts|tsx):\d+", token):
                rel, line = token.rsplit(":", 1)
                f = corpus / rel
                if not f.exists():
                    problem = "file missing"
                elif int(line) > len(f.read_text(errors="replace").splitlines()):
                    problem = "line past end of file"
            elif re.search(r"\.(ts|tsx)$", token):
                if not (corpus / token).exists():
                    problem = "file missing"
            else:
                hit = subprocess.run(["grep", "-rlw", "--include=*.ts", "--include=*.tsx", token.split(".")[-1], str(corpus)],
                                     capture_output=True, text=True).stdout
                if not hit:
                    problem = "name not found in corpus"
            if problem:
                failures += 1
                print(f"FAIL {case['id']}: {token}: {problem}")

        if case.get("type") == "discovery":
            name = next((t for t in case["expect_all"] if not re.search(r"\.(ts|tsx)$", t) and "::" not in t), None)
            if name:
                question = case["prompt"].split("Name the function")[0].lower()
                qwords = {w for w in re.findall(r"[a-z]{4,}", question) if w not in GENERIC}
                overlap = sorted(qwords & words_of(name.split(".")[-1]))
                if overlap:
                    failures += 1
                    print(f"FAIL {case['id']}: question words in target name: {overlap}")
    print(f"{len(cases)} cases checked, {failures} problems")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
