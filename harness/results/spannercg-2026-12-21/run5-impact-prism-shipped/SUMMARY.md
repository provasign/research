# prism-shipped-impact-2026-12-22

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 9, "arms": ["native", "prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2140", "prism_sha256": "2b07d60b053b7af5", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "scg-forced-probe-2026-12-21", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-22 11:53:21", "seeded_from": "scg-followup-impact-2026-12-22"}

| task | native task@5m | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli/native | prism_cli_shipped/native | solved (native, prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---:|---:|---|
| jackson-jsonnode-get | 0.0825 | 0.0408 | 0.0394 | 0.49 | 0.48 | yes, yes, yes |
| jackson-settable-set | 0.0636 | 0.0462 | 0.0451 | 0.73 | 0.71 | no, yes, yes |
| django-quotename | 0.0975 | 0.1095 | 0.1102 | 1.12 | 1.13 | yes, yes, yes |
| typeorm-driver-escape | 0.0618 | 0.0357 | 0.0374 | 0.58 | 0.61 | yes, yes, yes |
| jackson-writetypeprefix | 0.0717 | 0.0457 | 0.0471 | 0.64 | 0.66 | yes, yes, yes |
| grafana-checkhealth-impact | 0.1336 | 0.1207 | 0.1841 | 0.90 | 1.38 | no, no, no |
| grafana-querydata-impact | 0.1814 | 0.0789 | 0.1479 | 0.44 | 0.82 | no, no, no |
| jackson-serialize | 0.2238 | 0.1639 | 0.1603 | 0.73 | 0.72 | yes, yes, yes |
| guava-forwarding-delegate | 0.1242 | 0.2122 | 0.2870 | 1.71 | 2.31 | no, no, yes |

complete tasks: 9 of 9
native: solved 5/9; TASK cost @5m $1.040; @1h $1.296; STARTUP per cell @5m $0.0648; model requests 59; output tokens 44000
prism_cli: solved 6/9; TASK cost @5m $0.854 (0.821x native; cheaper on 7/9); @1h $1.079 (0.833x); STARTUP per cell @5m $0.0664; model requests 34; output tokens 38594
prism_cli_shipped: solved 7/9; TASK cost @5m $1.058 (1.018x native; cheaper on 6/9); @1h $1.321 (1.020x); STARTUP per cell @5m $0.0668; model requests 54; output tokens 44569

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 0.872, precision 0.951, F1 0.871 over 9 tasks
prism_cli: recall 0.990, precision 0.951, F1 0.965 over 9 tasks
prism_cli_shipped: recall 0.990, precision 0.952, F1 0.965 over 9 tasks
cells with unknown result (scorer failed): 0 []
