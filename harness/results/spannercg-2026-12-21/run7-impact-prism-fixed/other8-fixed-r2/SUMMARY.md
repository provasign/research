# steer-fixed-impact8-r2-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 8, "arms": ["native", "prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-main-impactnames", "prism_sha256": "cdeb6fdab5777bbe", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-fixed8-r2", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-24 00:30:42"}

| task | native task@5m | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli/native | prism_cli_shipped/native | solved (native, prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---:|---:|---|
| jackson-jsonnode-get | 0.0766 | 0.0386 | 0.0332 | 0.50 | 0.43 | yes, yes, yes |
| jackson-settable-set | 0.0860 | 0.0476 | 0.0437 | 0.55 | 0.51 | yes, yes, yes |
| django-quotename | 0.1166 | 0.1000 | 0.0988 | 0.86 | 0.85 | yes, yes, yes |
| typeorm-driver-escape | 0.0725 | 0.0346 | 0.0330 | 0.48 | 0.46 | yes, yes, yes |
| jackson-writetypeprefix | 0.0943 | 0.0465 | 0.0453 | 0.49 | 0.48 | no, yes, yes |
| grafana-checkhealth-impact | 0.1303 | 0.0936 | 0.1701 | 0.72 | 1.30 | no, no, no |
| grafana-querydata-impact | 0.1684 | 0.1387 | 0.1905 | 0.82 | 1.13 | no, no, no |
| jackson-serialize | 0.2640 | 0.2918 | 0.2056 | 1.11 | 0.78 | yes, yes, yes |

complete tasks: 8 of 8
native: solved 5/8; TASK cost @5m $1.009; @1h $1.244; STARTUP per cell @5m $0.0651; model requests 53; output tokens 45894
prism_cli: solved 6/8; TASK cost @5m $0.791 (0.784x native; cheaper on 7/8); @1h $1.000 (0.804x); STARTUP per cell @5m $0.0667; model requests 34; output tokens 34243
prism_cli_shipped: solved 6/8; TASK cost @5m $0.820 (0.813x native; cheaper on 6/8); @1h $1.039 (0.836x); STARTUP per cell @5m $0.0670; model requests 38; output tokens 33690

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 0.986, precision 0.943, F1 0.958 over 8 tasks
prism_cli: recall 0.989, precision 0.950, F1 0.963 over 8 tasks
prism_cli_shipped: recall 0.989, precision 0.948, F1 0.961 over 8 tasks
cells with unknown result (scorer failed): 0 []
