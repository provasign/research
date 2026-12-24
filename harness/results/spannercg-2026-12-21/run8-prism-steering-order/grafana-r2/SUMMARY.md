# steer-ab-r2-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 2, "arms": ["prism_cli_shipped", "prism_cli_shipped_b"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-steer-base", "prism_sha256": "9fefe3c835ea60f7", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-ab-r2", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-24 13:08:10"}

| task | prism_cli_shipped task@5m | prism_cli_shipped_b task@5m | prism_cli_shipped_b/prism_cli_shipped | solved (prism_cli_shipped, prism_cli_shipped_b) |
|---|---:|---:|---:|---|
| grafana-checkhealth-impact | 0.1916 | 0.1076 | 0.56 | no, no |
| grafana-querydata-impact | 0.1712 | 0.1630 | 0.95 | no, no |

complete tasks: 2 of 2
prism_cli_shipped: solved 0/2; TASK cost @5m $0.363; @1h $0.458; STARTUP per cell @5m $0.0726; model requests 16; output tokens 14496
prism_cli_shipped_b: solved 0/2; TASK cost @5m $0.271 (0.746x prism_cli_shipped; cheaper on 2/2); @1h $0.342 (0.745x); STARTUP per cell @5m $0.0726; model requests 12; output tokens 11237

site-list scores (impact tasks): mean recall / mean precision / mean F1
prism_cli_shipped: recall 0.956, precision 1.000, F1 0.977 over 2 tasks
prism_cli_shipped_b: recall 0.947, precision 1.000, F1 0.973 over 2 tasks
cells with unknown result (scorer failed): 0 []
