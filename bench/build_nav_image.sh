#!/usr/bin/env bash
# Build the two navigation-benchmark images from a pinned Saleor commit.
# Usage: bench/build_nav_image.sh <saleor checkout> [commit]
#   lcn-nav:<commit>         corpus + plugin + Semble model and index (no Serena index)
#   lcn-nav:<commit>-serena  the same + Serena's index in /app/.serena
set -euo pipefail

src="${1:?usage: bench/build_nav_image.sh <saleor checkout> [commit]}"
commit="${2:-f2f4d44476e0237916c37ff3cffcda2e8b87af8e}"
short="${commit:0:7}"
root="$(cd "$(dirname "$0")/.." && pwd)"
ctx="$root/bench/.build-nav"

rm -rf "$ctx"
mkdir -p "$ctx/corpus"
git -C "$src" archive "$commit" saleor | tar -x -C "$ctx/corpus"
uv run --script "$root/bench/check_nav_cases.py" "$ctx/corpus"
echo "corpus: $(find "$ctx/corpus" -name '*.py' | wc -l | tr -d ' ') Python files at $short"

cp -R "$root/plugins/local-code-navigator" "$ctx/plugin"
cp "$root/bench/Dockerfile" "$root/bench/warm.py" "$root/bench/warm_index.py" "$ctx/"
cp -R "$root/bench/contexts" "$ctx/contexts"
docker build -t "lcn-nav-base:$short" "$ctx"
docker build -t "lcn-nav:$short" --build-arg BASE="lcn-nav-base:$short" -f "$root/bench/Dockerfile.nav" "$ctx"
docker build -t "lcn-nav:$short-serena" --build-arg BASE="lcn-nav:$short" -f "$root/bench/Dockerfile.nav-serena" "$ctx"
echo "built lcn-nav:$short and lcn-nav:$short-serena"
