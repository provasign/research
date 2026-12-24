# steer-impact-r1-2026-12-23

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 1, "arms": ["native", "prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2150", "prism_sha256": "91b7bffa8d45a322", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-r1-2026-12-23", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-23 23:20:11"}

| task | native task@5m | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli/native | prism_cli_shipped/native | solved (native, prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---:|---:|---|
| guava-forwarding-delegate | 0.3495 | 0.2633 | 0.2250 | 0.75 | 0.64 | yes, no, no |

complete tasks: 1 of 1
native: solved 1/1; TASK cost @5m $0.349; @1h $0.413; STARTUP per cell @5m $0.0632; model requests 14; output tokens 18982
prism_cli: solved 0/1; TASK cost @5m $0.263 (0.753x native; cheaper on 1/1); @1h $0.317 (0.768x); STARTUP per cell @5m $0.0649; model requests 7; output tokens 15144
prism_cli_shipped: solved 0/1; TASK cost @5m $0.225 (0.644x native; cheaper on 1/1); @1h $0.268 (0.649x); STARTUP per cell @5m $0.0652; model requests 8; output tokens 12790

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 1.000, precision 1.000, F1 1.000 over 1 tasks
prism_cli: recall 0.997, precision 1.000, F1 0.999 over 1 tasks
prism_cli_shipped: recall 0.914, precision 0.997, F1 0.954 over 1 tasks
cells with unknown result (scorer failed): 0 []
