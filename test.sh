#!/bin/bash
set -euo pipefail

# Run from the project directory even when invoked from another directory.
cd "$(dirname "$0")"

# Keep drafts on the same filesystem as static/ for hard_link_static builds.
# The trap also removes temporary output when a later check fails.
draft_directory="$(mktemp -d "$PWD/.zola-drafts.XXXXXX")"
draft_output="$draft_directory/public"
trap 'rm -rf "$draft_directory"' EXIT

echo "=== 1/5 Building production site ==="
zola build
echo "  ✓"

# A nested preview also catches links that accidentally point at the host root.
echo "=== 2/5 Building drafts under a temporary university-style URL ==="
preview_url="https://example.test/people/demo/"
zola build --drafts --base-url "$preview_url" --output-dir "$draft_output"
echo "  ✓"

echo "=== 3/5 Verifying production and draft pages ==="
for page in about research; do
    [ -f "public/$page/index.html" ] || { echo "  ✗ Missing: $page"; exit 1; }
done
for lang in cn ja; do
    [ -f "public/$lang/about/index.html" ] || { echo "  ✗ Missing: $lang/about"; exit 1; }
done
# Teaching is optional. Hiding its menu item alone leaves the page public.
# Read only the top-level draft flag, before [extra] or the Markdown body.
if [ -f content/teaching.md ]; then
    [ -f "$draft_output/teaching/index.html" ] || { echo "  ✗ Missing teaching preview"; exit 1; }
    if awk '
        NR == 1 { next }
        /^[[:space:]]*(\+\+\+|\[)/ { exit }
        /^[[:space:]]*draft[[:space:]]*=[[:space:]]*true[[:space:]]*(#.*)?$/ { draft = 1 }
        END { exit !draft }
    ' content/teaching.md; then
        [ ! -e public/teaching/index.html ] || { echo "  ✗ Draft teaching page in production"; exit 1; }
    else
        [ -f public/teaching/index.html ] || { echo "  ✗ Missing: teaching"; exit 1; }
    fi
fi
[ ! -e "public/test" ] || { echo "  ✗ Draft test page found in production output"; exit 1; }
[ -f "$draft_output/test/index.html" ] || { echo "  ✗ Missing draft test page"; exit 1; }
# Check the actual menu destinations (including a renamed CV), HTML and sitemap.
python3 -B tests/check_output.py public
python3 -B tests/check_output.py "$draft_output" --base-url "$preview_url"
echo "  ✓"

# Discover every suite so newly merged navigation/theme tests also run in CI.
echo "=== 4/5 Checking regressions ==="
python3 -B -m unittest discover --start-directory tests --pattern 'test_*.py' --verbose
echo "  ✓"

echo "=== 5/5 Checking internal and external links ==="
zola check
echo "  ✓"

echo "=== All tests passed ==="
