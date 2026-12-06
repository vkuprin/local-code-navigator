# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pyyaml==6.0.2",
# ]
# ///

"""Check every navigation case against the exact corpus before anything runs.

For each expected or decoy token in evals/cases-saleor.yaml:
- `path:line` must name an existing file and a line that exists;
- `path::name` must name an existing file that defines `name` (last part after a dot);
- a bare name must be defined somewhere in the corpus.
Discovery cases also get a word-overlap report: no content word of the question may
appear in the target's name or docstring.

Usage: uv run --script bench/check_nav_cases.py <corpus root containing saleor/>
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases-saleor.yaml"
GENERIC = set("""where which function method code this that when what does happen happens made
make name answer line file path final only with from into your there their than then they them
have will would should could about each every given other some such also more most just like
find before after while because until being been were been does done need needs used uses using
outside tests test change changes must gets gets required parameter call calls called""".split())


def definitions(tree: ast.AST) -> dict[str, ast.AST]:
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.setdefault(node.name, node)
    return out


def main() -> int:
    corpus = Path(sys.argv[1])
    if not CASES.exists():
        print(f"no {CASES.name} yet, skipping case checks")
        return 0
    cases = yaml.safe_load(CASES.read_text())
    failures = 0
    parsed: dict[Path, dict] = {}

    def defs_of(path: Path) -> dict:
        if path not in parsed:
            parsed[path] = definitions(ast.parse(path.read_text(errors="replace")))
        return parsed[path]

    all_defs: set[str] | None = None
    for case in cases:
        for token in (case.get("expect_all") or []) + (case.get("expect_none") or []):
            problem = None
            if "::" in token:
                rel, name = token.split("::", 1)
                f = corpus / rel
                if not f.exists():
                    problem = "file missing"
                elif name.split(".")[-1] not in defs_of(f):
                    problem = f"no definition of {name} in file"
            elif re.fullmatch(r".+\.py:\d+", token):
                rel, line = token.rsplit(":", 1)
                f = corpus / rel
                if not f.exists():
                    problem = "file missing"
                elif int(line) > len(f.read_text(errors="replace").splitlines()):
                    problem = "line past end of file"
            elif token.endswith(".py"):
                if not (corpus / token).exists():
                    problem = "file missing"
            else:
                if all_defs is None:
                    all_defs = set()
                    for p in corpus.rglob("*.py"):
                        all_defs |= set(defs_of(p))
                if token.split(".")[-1] not in all_defs:
                    problem = "not defined anywhere"
            if problem:
                failures += 1
                print(f"FAIL {case['id']}: {token}: {problem}")

        if case.get("type") == "discovery":
            target_file = next((t for t in case["expect_all"] if t.endswith(".py")), None)
            target_name = next((t for t in case["expect_all"] if not t.endswith(".py") and "::" not in t), None)
            if target_file and target_name:
                node = defs_of(corpus / target_file).get(target_name)
                words = {w for w in re.findall(r"[a-z]{4,}", case["prompt"].lower().split("End your answer")[0])
                         if w not in GENERIC}
                doc = (ast.get_docstring(node) or "").lower() if node else ""
                name_parts = set(target_name.lower().split("_"))
                overlap = sorted(w for w in words if w in name_parts or re.search(rf"\b{w}", doc))
                if overlap:
                    failures += 1
                    print(f"FAIL {case['id']}: question words in target name or docstring: {overlap}")
    print(f"{len(cases)} cases checked, {failures} problems")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
