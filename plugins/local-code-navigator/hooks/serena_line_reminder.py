#!/usr/bin/env python3
"""PostToolUse: after every Serena call, remind the agent that Serena's lines are 0-based.

Serena reports line numbers counted from 0. Agents copy them as they are, so an answer
that names the right call site is one line off. The same sentence in the skill fixed
this in 9 of 12 Python answers and 5 of 24 TypeScript answers in the benchmark; repeated
right after each Serena result, it fixed 12 of 12 and 23 of 24 (see BENCHMARKS.md).

Prints Claude Code's PostToolUse JSON with `additionalContext`. Never blocks.
"""

import json
import sys

MESSAGE = ("Serena counts line numbers from 0. Add 1 to every line number in this result "
           "before you use or report it.")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not str(payload.get("tool_name") or "").startswith("mcp__serena__"):
        return 0
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": MESSAGE}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
