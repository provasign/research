# steer-ab-r3-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 2, "arms": ["prism_cli_shipped", "prism_cli_shipped_b"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-steer-base", "prism_sha256": "9fefe3c835ea60f7", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-ab-r3", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-24 13:17:24"}

| task | prism_cli_shipped task@5m | prism_cli_shipped_b task@5m | prism_cli_shipped_b/prism_cli_shipped | solved (prism_cli_shipped, prism_cli_shipped_b) |
|---|---:|---:|---:|---|
| grafana-checkhealth-impact | 0.1407 | 0.1287 | 0.91 | no, no |
| grafana-querydata-impact | 0.1782 | 0.1549 | 0.87 | no, no |

complete tasks: 2 of 2
prism_cli_shipped: solved 0/2; TASK cost @5m $0.319; @1h $0.403; STARTUP per cell @5m $0.0725; model requests 14; output tokens 12748
prism_cli_shipped_b: solved 0/2; TASK cost @5m $0.284 (0.889x prism_cli_shipped; cheaper on 2/2); @1h $0.356 (0.882x); STARTUP per cell @5m $0.0726; model requests 13; output tokens 11995

site-list scores (impact tasks): mean recall / mean precision / mean F1
prism_cli_shipped: recall 0.956, precision 1.000, F1 0.977 over 2 tasks
prism_cli_shipped_b: recall 0.963, precision 0.992, F1 0.977 over 2 tasks
cells with unknown result (scorer failed): 0 []
