#!/bin/sh
# Cross-platform Python launcher for the GreenSkill scripts.
# Usage: sh run.sh <script.py> [args...]      e.g. sh run.sh greenscan.py src --format brief
# Picks the first interpreter that really runs Python >= 3.10, in this order:
#   $GREENSKILL_PYTHON, then (Windows) py -3, python, python3 / (POSIX) python3, python.
# On Windows, `python3`/`python` may be Microsoft Store stubs that exit non-zero: they are skipped.
# The resolved executable is cached (one Python start-up saved per call: matters for the hook).
here=$(dirname -- "$0")
script=$1
[ -n "$script" ] || { echo "usage: sh run.sh <script.py> [args...]" >&2; exit 2; }
shift

cache="${TMPDIR:-${TEMP:-/tmp}}/greenskill-python-path"
if [ -z "$GREENSKILL_PYTHON" ] && [ -r "$cache" ]; then
  exe=$(cat "$cache" 2>/dev/null)
  [ -n "$exe" ] && [ -f "$exe" ] && exec "$exe" "$here/$script" "$@"
fi

# Prints sys.executable if the candidate is a real Python >= 3.10.
probe() {
  "$@" -c "import sys; sys.exit(1) if sys.version_info < (3, 10) else print(sys.executable)" 2>/dev/null </dev/null
}

if [ -n "$GREENSKILL_PYTHON" ]; then
  exe=$(probe $GREENSKILL_PYTHON) && [ -n "$exe" ] && exec "$exe" "$here/$script" "$@"
fi
if [ "$OS" = "Windows_NT" ]; then cands="py_-3 python python3"; else cands="python3 python"; fi
for c in $cands; do
  c=$(printf '%s' "$c" | tr '_' ' ')
  # shellcheck disable=SC2086
  exe=$(probe $c) || continue
  [ -n "$exe" ] || continue
  printf '%s\n' "$exe" > "$cache" 2>/dev/null
  exec "$exe" "$here/$script" "$@"
done
echo "greenskill: Python >= 3.10 introuvable (essayé : \$GREENSKILL_PYTHON, py -3, python3, python)." >&2
exit 127
