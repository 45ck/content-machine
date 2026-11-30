#!/usr/bin/env bash
# Grammar, spelling (Harper) and terminology (Vale) on changed Markdown lines.
# Usage: qa/lint-prose.sh [--staged | --all | --base REF] [--json] [paths...]
# Needs Python 3.11+; the first run downloads two pinned binaries.
set -euo pipefail
cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "${BASH_SOURCE[0]}")"
if [[ "${1:-}" == "--staged" ]]; then
  # Pre-commit: nothing to do (and no Python needed) unless Markdown is staged.
  # --quiet exits 1 when there are differences; no pipe, so no SIGPIPE on big changes.
  if git diff --cached --quiet --diff-filter=ACMR -- '*.md'; then exit 0; fi
fi
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
  echo "prose: Python 3.11+ is required (python3 not found or too old)" >&2
  exit 1
fi
exec python3 qa/prose/check.py "$@"
