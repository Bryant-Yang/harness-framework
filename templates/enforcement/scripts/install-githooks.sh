#!/usr/bin/env bash
# Wire repository-tracked .githooks into local git config safely.
# Resolves the target Git repository from this script's own location, not caller $PWD.
# Exit: 0 PASS, 2 configuration / environment error.
set -uo pipefail
FORCE=0
HOOKS_REL=".githooks"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --force) FORCE=1; shift ;;
    *) echo "ERROR: unknown argument: $1" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)" || exit 2
ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null)" || {
  printf 'ERROR: %s is not inside a Git worktree\n' "$SCRIPT_DIR" >&2
  exit 2
}

HOOKS_DIR="$ROOT/$HOOKS_REL"
if [ ! -d "$HOOKS_DIR" ]; then
  printf 'ERROR: missing hooks directory %s\n' "$HOOKS_DIR" >&2
  exit 2
fi

found_hook=0
for hook in pre-commit commit-msg; do
  if [ -f "$HOOKS_DIR/$hook" ]; then
    chmod +x "$HOOKS_DIR/$hook" || exit 2
    found_hook=$((found_hook + 1))
  fi
done
if [ "$found_hook" -eq 0 ]; then
  printf 'ERROR: no supported hooks (pre-commit / commit-msg) found in %s\n' "$HOOKS_DIR" >&2
  exit 2
fi

CURRENT="$(git -C "$ROOT" config --local --get core.hooksPath)"
cfg_status=$?
if [ "$cfg_status" -ne 0 ] && [ "$cfg_status" -ne 1 ]; then
  printf 'ERROR: git config --get core.hooksPath exited %s\n' "$cfg_status" >&2
  exit 2
fi
if [ "$cfg_status" -eq 0 ] && [ -n "$CURRENT" ] && [ "$CURRENT" != "$HOOKS_REL" ] && [ "$FORCE" -ne 1 ]; then
  printf 'ERROR: core.hooksPath is already "%s"; pass --force to replace with "%s"\n' "$CURRENT" "$HOOKS_REL" >&2
  exit 2
fi

git -C "$ROOT" config --local core.hooksPath "$HOOKS_REL" || exit 2
printf 'PASS: wired core.hooksPath=%s in %s\n' "$HOOKS_REL" "$ROOT"
