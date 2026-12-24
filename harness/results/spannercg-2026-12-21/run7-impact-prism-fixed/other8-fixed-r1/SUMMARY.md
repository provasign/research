# steer-fixed-impact8-r1-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 8, "arms": ["native", "prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-main-impactnames", "prism_sha256": "cdeb6fdab5777bbe", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-fixed8-r1", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-24 00:03:43"}

| task | native task@5m | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli/native | prism_cli_shipped/native | solved (native, prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---:|---:|---|
| jackson-jsonnode-get | 0.0711 | 0.0433 | 0.0308 | 0.61 | 0.43 | yes, yes, yes |
| jackson-settable-set | 0.1028 | 0.0444 | 0.0419 | 0.43 | 0.41 | yes, yes, yes |
| django-quotename | 0.1050 | 0.1495 | 0.1485 | 1.42 | 1.42 | yes, yes, yes |
| typeorm-driver-escape | 0.0885 | 0.0369 | 0.0386 | 0.42 | 0.44 | yes, yes, yes |
| jackson-writetypeprefix | 0.0895 | 0.0476 | 0.0503 | 0.53 | 0.56 | yes, yes, yes |
| grafana-checkhealth-impact | 0.1325 | 0.1716 | 0.1898 | 1.30 | 1.43 | no, no, no |
| grafana-querydata-impact | 0.1175 | 0.1400 | 0.1398 | 1.19 | 1.19 | no, no, no |
| jackson-serialize | 0.1826 | 0.2216 | 0.2284 | 1.21 | 1.25 | yes, yes, yes |

complete tasks: 8 of 8
native: solved 6/8; TASK cost @5m $0.890; @1h $1.101; STARTUP per cell @5m $0.0651; model requests 49; output tokens 39711
prism_cli: solved 6/8; TASK cost @5m $0.855 (0.961x native; cheaper on 4/8); @1h $1.078 (0.979x); STARTUP per cell @5m $0.0667; model requests 44; output tokens 34094
prism_cli_shipped: solved 6/8; TASK cost @5m $0.868 (0.976x native; cheaper on 4/8); @1h $1.084 (0.984x); STARTUP per cell @5m $0.0670; model requests 46; output tokens 35571

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 0.989, precision 0.947, F1 0.961 over 8 tasks
prism_cli: recall 0.989, precision 0.947, F1 0.960 over 8 tasks
prism_cli_shipped: recall 0.985, precision 0.942, F1 0.957 over 8 tasks
cells with unknown result (scorer failed): 0 []
