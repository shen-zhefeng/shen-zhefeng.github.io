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
unset SAM_CHECK_DRAFTS
zola build
echo "  ✓"

# A nested preview also catches links that accidentally point at the host root.
echo "=== 2/5 Building drafts under a temporary university-style URL ==="
preview_url="https://example.test/people/demo/"
SAM_CHECK_DRAFTS=1 zola build --drafts --base-url "$preview_url" --output-dir "$draft_output"
echo "  ✓"

echo "=== 3/5 Verifying production and draft pages ==="
[ ! -e "public/test" ] || { echo "  ✗ Draft test page found in production output"; exit 1; }
[ -f "$draft_output/test/index.html" ] || { echo "  ✗ Missing draft test page"; exit 1; }
# Check the actual menu destinations (including a renamed CV), HTML and sitemap.
python3 -B tests/check_output.py public
# Match Zola's preview paths to production, even for translated or renamed pages.
python3 -B tests/check_output.py "$draft_output" --base-url "$preview_url" --production public
echo "  ✓"

# Discover every suite so newly merged navigation/theme tests also run in CI.
echo "=== 4/5 Checking regressions ==="
python3 -B -m unittest discover --start-directory tests --pattern 'test_*.py' --verbose
echo "  ✓"

echo "=== 5/5 Checking internal and external links ==="
zola check
# Zola's source check can miss URLs inside rendered components and HTML.
python3 -B tests/check_external.py public "$draft_output/index.html"
echo "  ✓"

echo "=== All tests passed ==="
