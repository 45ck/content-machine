#!/usr/bin/env bash
# Grammar, spelling (Harper) and terminology (Vale) on changed Markdown lines.
# Usage: qa/lint-prose.sh [--staged | --all | --base REF] [--json] [paths...]
set -euo pipefail
exec python3 "$(dirname "${BASH_SOURCE[0]}")/prose/check.py" "$@"
