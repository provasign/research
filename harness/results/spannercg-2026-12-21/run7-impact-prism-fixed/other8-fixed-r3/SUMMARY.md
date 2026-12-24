# steer-fixed-impact8-r3-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 8, "arms": ["native", "prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-main-impactnames", "prism_sha256": "cdeb6fdab5777bbe", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-fixed8-r3", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-24 00:55:39"}

| task | native task@5m | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli/native | prism_cli_shipped/native | solved (native, prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---:|---:|---|
| jackson-jsonnode-get | 0.0795 | 0.0397 | 0.0396 | 0.50 | 0.50 | yes, yes, yes |
| jackson-settable-set | 0.0703 | 0.0447 | 0.0454 | 0.64 | 0.65 | no, yes, yes |
| django-quotename | 0.0948 | 0.0929 | 0.1010 | 0.98 | 1.06 | yes, yes, yes |
| typeorm-driver-escape | 0.0772 | 0.0382 | 0.0330 | 0.50 | 0.43 | yes, yes, yes |
| jackson-writetypeprefix | 0.0580 | 0.0487 | 0.0464 | 0.84 | 0.80 | yes, yes, yes |
| grafana-checkhealth-impact | 0.1398 | 0.0771 | 0.1263 | 0.55 | 0.90 | no, no, no |
| grafana-querydata-impact | 0.1445 | 0.1663 | 0.2156 | 1.15 | 1.49 | no, no, no |
| jackson-serialize | 0.2118 | 0.1335 | 0.1733 | 0.63 | 0.82 | yes, yes, yes |

complete tasks: 8 of 8
native: solved 5/8; TASK cost @5m $0.876; @1h $1.087; STARTUP per cell @5m $0.0651; model requests 50; output tokens 38095
prism_cli: solved 6/8; TASK cost @5m $0.641 (0.732x native; cheaper on 7/8); @1h $0.818 (0.753x); STARTUP per cell @5m $0.0667; model requests 31; output tokens 26128
prism_cli_shipped: solved 6/8; TASK cost @5m $0.781 (0.891x native; cheaper on 6/8); @1h $0.982 (0.904x); STARTUP per cell @5m $0.0670; model requests 37; output tokens 33601

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 0.961, precision 0.941, F1 0.943 over 8 tasks
prism_cli: recall 0.989, precision 0.944, F1 0.959 over 8 tasks
prism_cli_shipped: recall 0.989, precision 0.948, F1 0.961 over 8 tasks
cells with unknown result (scorer failed): 0 []
