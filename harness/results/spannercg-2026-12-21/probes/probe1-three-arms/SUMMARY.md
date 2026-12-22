# spannercg-probe-2026-12-21

meta: {"manifest": "results/seeded32-manifest.json", "tasks": 1, "arms": ["native", "prism_cli", "spannercg"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2140", "prism_sha256": "2b07d60b053b7af5", "spannercg_bin": "~/.cache/prism-bench-bin/spannercg-0.1.19/bin/spannercg", "spannercg_scip_cmd": null, "order_seed": "spannercg-probe-2026-12-21", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-21 20:52:15"}

| task | native task@5m | prism_cli task@5m | spannercg task@5m | prism_cli/native | spannercg/native | solved (native, prism_cli, spannercg) |
|---|---:|---:|---:|---:|---:|---|
| seed__click__version_option_kwonly | 0.0570 | 0.0626 | 0.0482 | 1.10 | 0.84 | yes, yes, yes |

complete tasks: 1 of 1
native: solved 1/1; TASK cost @5m $0.057; @1h $0.070; STARTUP per cell @5m $0.0630; model requests 6; output tokens 2055
prism_cli: solved 1/1; TASK cost @5m $0.063 (1.097x native; cheaper on 0/1); @1h $0.076 (1.082x); STARTUP per cell @5m $0.0647; model requests 7; output tokens 2210
spannercg: solved 1/1; TASK cost @5m $0.048 (0.844x native; cheaper on 1/1); @1h $0.058 (0.833x); STARTUP per cell @5m $0.0690; model requests 5; output tokens 1902
cells with unknown result (scorer failed): 0 []
