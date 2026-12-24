# steer-fixed-guava-r1-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 1, "arms": ["prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-main-impactnames", "prism_sha256": "cdeb6fdab5777bbe", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-fixed-r1", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-23 23:56:31"}

| task | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli_shipped/prism_cli | solved (prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---|
| guava-forwarding-delegate | 0.1529 | 0.1515 | 0.99 | yes, yes |

complete tasks: 1 of 1
prism_cli: solved 1/1; TASK cost @5m $0.153; @1h $0.172; STARTUP per cell @5m $0.0648; model requests 2; output tokens 11828
prism_cli_shipped: solved 1/1; TASK cost @5m $0.151 (0.990x prism_cli; cheaper on 1/1); @1h $0.171 (0.992x); STARTUP per cell @5m $0.0650; model requests 2; output tokens 11659

site-list scores (impact tasks): mean recall / mean precision / mean F1
prism_cli: recall 1.000, precision 1.000, F1 1.000 over 1 tasks
prism_cli_shipped: recall 1.000, precision 1.000, F1 1.000 over 1 tasks
cells with unknown result (scorer failed): 0 []
