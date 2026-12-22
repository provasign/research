# scg-forced-2026-12-21

meta: {"manifest": "results/scg-forced-manifest.json", "tasks": 19, "arms": ["native", "prism_cli", "spannercg_forced"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2140", "prism_sha256": "2b07d60b053b7af5", "spannercg_bin": null, "spannercg_scip_cmd": "~/.cache/prism-bench-bin/scip-tools/build-scip.sh", "order_seed": "scg-forced-probe-2026-12-21", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-21 22:38:19"}

| task | native task@5m | prism_cli task@5m | spannercg_forced task@5m | prism_cli/native | spannercg_forced/native | solved (native, prism_cli, spannercg_forced) |
|---|---:|---:|---:|---:|---:|---|
| jackson-jsonnode-get | 0.0825 | 0.0408 | 0.1676 | 0.49 | 2.03 | yes, yes, yes |
| jackson-settable-set | 0.0636 | 0.0462 | 0.1728 | 0.73 | 2.72 | no, yes, no |
| django-quotename | 0.0975 | 0.1095 | 0.5778 | 1.12 | 5.93 | yes, yes, no |
| typeorm-driver-escape | 0.0618 | 0.0357 | 0.3687 | 0.58 | 5.97 | yes, yes, no |
| jackson-writetypeprefix | 0.0717 | 0.0457 | 0.5368 | 0.64 | 7.48 | yes, yes, no |
| grafana-checkhealth-impact | 0.1336 | 0.1207 | 0.6714 | 0.90 | 5.02 | no, no, no |
| grafana-querydata-impact | 0.1814 | 0.0789 | 0.3086 | 0.44 | 1.70 | no, no, no |
| jackson-serialize | 0.2238 | 0.1639 | 0.2129 | 0.73 | 0.95 | yes, yes, no |
| guava-forwarding-delegate | 0.1242 | 0.2122 | 0.7707 | 1.71 | 6.20 | no, no, no |

complete tasks: 9 of 9
native: solved 5/9; TASK cost @5m $1.040; @1h $1.296; STARTUP per cell @5m $0.0648; model requests 59; output tokens 44000
prism_cli: solved 6/9; TASK cost @5m $0.854 (0.821x native; cheaper on 7/9); @1h $1.079 (0.833x); STARTUP per cell @5m $0.0664; model requests 34; output tokens 38594
spannercg_forced: solved 1/9; TASK cost @5m $3.787 (3.641x native; cheaper on 1/9); @1h $4.717 (3.641x); STARTUP per cell @5m $0.0727; model requests 165; output tokens 115038

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 0.872, precision 0.951, F1 0.871 over 9 tasks
prism_cli: recall 0.990, precision 0.951, F1 0.965 over 9 tasks
spannercg_forced: recall 0.800, precision 0.940, F1 0.829 over 9 tasks
cells with unknown result (scorer failed): 0 []
