#!/bin/sh
# Pinned launcher for the benchmark's spannercg arm: SpannerCG 0.1.19 on node 26
# (the agent's PATH pins node 20 for JS tasks; SpannerCG needs >= 22.13).
exec /opt/homebrew/opt/node@26/bin/node "~/.cache/prism-bench-bin/spannercg-0.1.19/node_modules/@google-cloud/spannercg/dist/bin/codegraph.js" "$@"
