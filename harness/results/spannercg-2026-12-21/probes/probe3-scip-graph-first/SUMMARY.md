# spannercg-probe3-2026-12-21

meta: {"manifest": "results/seeded32-manifest.json", "tasks": 1, "arms": ["spannercg_first", "spannercg"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2140", "prism_sha256": "2b07d60b053b7af5", "spannercg_bin": "~/.cache/prism-bench-bin/spannercg-0.1.19/bin/spannercg", "spannercg_scip_cmd": "~/.cache/prism-bench-bin/scip-tools/build-scip.sh", "order_seed": "spannercg-probe3-2026-12-21", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-21 21:01:22"}

| task | spannercg_first task@5m | spannercg task@5m | spannercg/spannercg_first | solved (spannercg_first, spannercg) |
|---|---:|---:|---:|---|
| wide__h3__EventStream_push | 0.0916 | 0.0723 | 0.79 | yes, yes |

complete tasks: 1 of 1
spannercg_first: solved 1/1; TASK cost @5m $0.092; @1h $0.113; STARTUP per cell @5m $0.0811; model requests 8; output tokens 2546
spannercg: solved 1/1; TASK cost @5m $0.072 (0.788x spannercg_first; cheaper on 1/1); @1h $0.086 (0.755x); STARTUP per cell @5m $0.0806; model requests 7; output tokens 2743
cells with unknown result (scorer failed): 0 []
