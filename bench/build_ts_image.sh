#!/usr/bin/env bash
# Build the two TypeScript-benchmark images from a pinned Outline commit.
# Usage: bench/build_ts_image.sh <outline checkout> [commit]
#   lcn-ts:<short>         corpus + plugin + Semble model and index (no Serena index)
#   lcn-ts:<short>-serena  the same + Serena's index (TypeScript language server) in /app/.serena
set -euo pipefail

src="${1:?usage: bench/build_ts_image.sh <outline checkout> [commit]}"
commit="${2:-410f9d2ce2b192a2d84970ffff596357eb70f064}"
short="${commit:0:7}"
root="$(cd "$(dirname "$0")/.." && pwd)"
ctx="$root/bench/.build-ts"

rm -rf "$ctx"
mkdir -p "$ctx/corpus"
git -C "$src" archive "$commit" app server shared plugins tsconfig.json package.json | tar -x -C "$ctx/corpus"
if [ -f "$root/evals/cases-outline.yaml" ]; then
  uv run --script "$root/bench/check_ts_cases.py" "$ctx/corpus"
fi
echo "corpus: $(find "$ctx/corpus" \( -name '*.ts' -o -name '*.tsx' \) | wc -l | tr -d ' ') TypeScript files at $short"

cp -R "$root/plugins/local-code-navigator" "$ctx/plugin"
cp "$root/bench/Dockerfile" "$root/bench/warm.py" "$root/bench/warm_index.py" "$ctx/"
cp -R "$root/bench/contexts" "$ctx/contexts"
docker build -t "lcn-ts-base:$short" "$ctx"
docker build -t "lcn-ts:$short" --build-arg BASE="lcn-ts-base:$short" -f "$root/bench/Dockerfile.nav" "$ctx"
docker build -t "lcn-ts:$short-serena" --build-arg BASE="lcn-ts:$short" --build-arg SERENA_LANG=typescript \
  -f "$root/bench/Dockerfile.nav-serena" "$ctx"
echo "built lcn-ts:$short and lcn-ts:$short-serena"
