#!/usr/bin/env bash
# Build the benchmark image from a pinned corpus commit.
# Usage: bench/build_image.sh <site-spy checkout> [commit]
#
# The corpus is a private repository, so it is never copied into this one: it is
# exported with `git archive` at a pinned commit into bench/.build/, which is ignored.
# A working tree is never used. An earlier run pointed at one, another session edited
# the file mid-run, and the symbol under test moved.
set -euo pipefail

src="${1:?usage: bench/build_image.sh <site-spy checkout> [commit]}"
commit="${2:-668744234}"
root="$(cd "$(dirname "$0")/.." && pwd)"
ctx="$root/bench/.build"

rm -rf "$ctx"
mkdir -p "$ctx/corpus"
git -C "$src" archive "$commit" server/changedetectionio | tar -x -C "$ctx/corpus" --strip-components=2

# Every case's ground truth, asserted against this exact corpus before anything runs.
fail=0
at() { # file line text
  if ! sed -n "${2}p" "$ctx/corpus/$1" | grep -qF -- "$3"; then
    echo "ground truth moved: $1:$2 should contain: $3" >&2
    fail=1
  fi
}
at worker.py 926 "await send_content_changed_notification("
at worker.py 1191 "async def send_content_changed_notification("
at worker.py 1199 "notification_service.send_content_changed_notification("
at notification_service.py 781 "def send_content_changed_notification(self"
at env_utils.py 29 "is not a valid integer, using default"
at worker.py 161 "def _should_auto_heal_diff(datastore, watch):"
at worker.py 163 "from changedetectionio.watch_quality import should_auto_heal"
at watch_quality.py 117 "def should_auto_heal(datastore, watch):"
at content_fetchers/fetch_quality.py 31 "def assess_fetch_quality("
at store/sqlite_db.py 418 "def watch_quality_circuit_open("
at browser_steps/browser_steps.py 430 "def has_expired("
at flask_app.py 271 "def _dynamic_daily_limit("
literal_files="$(grep -rlF "is not a valid integer, using default" "$ctx/corpus" | wc -l | tr -d ' ')"
[ "$literal_files" = 1 ] || { echo "literal string is in $literal_files files, expected 1" >&2; fail=1; }
rename_hits="$(grep -rF "_should_auto_heal_diff" "$ctx/corpus" | wc -l | tr -d ' ')"
[ "$rename_hits" = 2 ] || { echo "_should_auto_heal_diff occurs $rename_hits times, expected 2" >&2; fail=1; }
[ "$fail" = 0 ] || exit 1
echo "ground truth holds at $commit ($(find "$ctx/corpus" -name '*.py' | wc -l | tr -d ' ') Python files)"

cp -R "$root/plugins/local-code-navigator" "$ctx/plugin"
cp "$root/bench/Dockerfile" "$root/bench/warm.py" "$ctx/"
docker build -t "lcn-bench:$commit" "$ctx"
echo "built lcn-bench:$commit"
