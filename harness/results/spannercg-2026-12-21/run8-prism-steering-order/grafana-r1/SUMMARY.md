# steer-ab-r1-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 2, "arms": ["prism_cli_shipped", "prism_cli_shipped_b"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-steer-base", "prism_sha256": "9fefe3c835ea60f7", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-ab-r1", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-24 13:02:46"}

| task | prism_cli_shipped task@5m | prism_cli_shipped_b task@5m | prism_cli_shipped_b/prism_cli_shipped | solved (prism_cli_shipped, prism_cli_shipped_b) |
|---|---:|---:|---:|---|
| grafana-checkhealth-impact | 0.1420 | 0.0987 | 0.70 | no, no |
| grafana-querydata-impact | 0.2200 | 0.1999 | 0.91 | no, no |

complete tasks: 2 of 2
prism_cli_shipped: solved 0/2; TASK cost @5m $0.362; @1h $0.446; STARTUP per cell @5m $0.0725; model requests 19; output tokens 14358
prism_cli_shipped_b: solved 0/2; TASK cost @5m $0.299 (0.825x prism_cli_shipped; cheaper on 2/2); @1h $0.374 (0.839x); STARTUP per cell @5m $0.0726; model requests 13; output tokens 12525

site-list scores (impact tasks): mean recall / mean precision / mean F1
prism_cli_shipped: recall 0.956, precision 1.000, F1 0.977 over 2 tasks
prism_cli_shipped_b: recall 0.956, precision 0.992, F1 0.974 over 2 tasks
cells with unknown result (scorer failed): 0 []
