#!/bin/bash
# build-scip.sh <worktree> <out-dir> <lang>: one SCIP artifact for the task's
# language, written to <out-dir>/index.scip. Runs in the agent's environment
# (pinned Go, JDK, Python venv); node tools run on node 26.
set -euo pipefail
WT="$1"; OUT="$2"; LANG_ID="$3"
T="~/.cache/prism-bench-bin/scip-tools"; NODE=/opt/homebrew/opt/node@26/bin/node
cd "$WT"
case "$LANG_ID" in
  go)      "$T/bin/scip-go" --output "$OUT/index.scip" ;;
  java)    PATH="$T/bin:$PATH" "$T/bin/scip-java" index --output "$OUT/index.scip" ;;
  python)  "$NODE" "$T/node_modules/@sourcegraph/scip-python/index.js" index . --project-name "$(basename "$WT")" --output "$OUT/index.scip" ;;
  ts|js)   if [ -f pnpm-workspace.yaml ]; then WS=--pnpm-workspaces; else WS=; fi
           "$NODE" "$T/node_modules/@sourcegraph/scip-typescript/dist/src/main.js" index $WS --output "$OUT/index.scip" ;;
  *)       echo "no SCIP indexer for language $LANG_ID" >&2; exit 2 ;;
esac
