# steer-impact-r2-2026-12-23

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 1, "arms": ["native", "prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2150", "prism_sha256": "91b7bffa8d45a322", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-r2-2026-12-23", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-23 23:26:18"}

| task | native task@5m | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli/native | prism_cli_shipped/native | solved (native, prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---:|---:|---|
| guava-forwarding-delegate | 0.2781 | 0.2467 | 0.2442 | 0.89 | 0.88 | no, yes, no |

complete tasks: 1 of 1
native: solved 0/1; TASK cost @5m $0.278; @1h $0.321; STARTUP per cell @5m $0.0632; model requests 13; output tokens 16279
prism_cli: solved 1/1; TASK cost @5m $0.247 (0.887x native; cheaper on 1/1); @1h $0.295 (0.917x); STARTUP per cell @5m $0.0649; model requests 9; output tokens 13576
prism_cli_shipped: solved 0/1; TASK cost @5m $0.244 (0.878x native; cheaper on 1/1); @1h $0.297 (0.925x); STARTUP per cell @5m $0.0652; model requests 7; output tokens 13087

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 0.982, precision 0.997, F1 0.989 over 1 tasks
prism_cli: recall 1.000, precision 1.000, F1 1.000 over 1 tasks
prism_cli_shipped: recall 0.997, precision 1.000, F1 0.999 over 1 tasks
cells with unknown result (scorer failed): 0 []
