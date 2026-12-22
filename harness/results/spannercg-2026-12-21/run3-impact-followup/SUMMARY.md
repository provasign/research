# scg-followup-impact-2026-12-22

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 9, "arms": ["native", "prism_cli", "spannercg_forced", "spannercg_tools_forced", "spannercg_plugin", "spannercg"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2140", "prism_sha256": "2b07d60b053b7af5", "spannercg_bin": "~/.cache/prism-bench-bin/spannercg-0.1.19/bin/spannercg", "spannercg_scip_cmd": "~/.cache/prism-bench-bin/scip-tools/build-scip.sh", "order_seed": "scg-forced-probe-2026-12-21", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-22 08:17:07"}

| task | native task@5m | prism_cli task@5m | spannercg_forced task@5m | spannercg_tools_forced task@5m | spannercg_plugin task@5m | spannercg task@5m | prism_cli/native | spannercg_forced/native | spannercg_tools_forced/native | spannercg_plugin/native | spannercg/native | solved (native, prism_cli, spannercg_forced, spannercg_tools_forced, spannercg_plugin, spannercg) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| jackson-jsonnode-get | 0.0825 | 0.0408 | 0.1676 | 0.1663 | 0.0767 | 0.0671 | 0.49 | 2.03 | 2.01 | 0.93 | 0.81 | yes, yes, yes, yes, yes, no |
| jackson-settable-set | 0.0636 | 0.0462 | 0.1728 | 0.1901 | 0.0666 | 0.0750 | 0.73 | 2.72 | 2.99 | 1.05 | 1.18 | no, yes, no, no, no, no |
| django-quotename | 0.0975 | 0.1095 | 0.5778 | 0.5201 | 0.0993 | 0.0938 | 1.12 | 5.93 | 5.33 | 1.02 | 0.96 | yes, yes, no, no, yes, yes |
| typeorm-driver-escape | 0.0618 | 0.0357 | 0.3687 | 0.1308 | 0.0730 | 0.0700 | 0.58 | 5.97 | 2.12 | 1.18 | 1.13 | yes, yes, no, yes, yes, yes |
| jackson-writetypeprefix | 0.0717 | 0.0457 | 0.5368 | 0.1230 | 0.0748 | 0.0697 | 0.64 | 7.48 | 1.71 | 1.04 | 0.97 | yes, yes, no, yes, yes, yes |
| grafana-checkhealth-impact | 0.1336 | 0.1207 | 0.6714 | 0.2274 | 0.1241 | 0.0747 | 0.90 | 5.02 | 1.70 | 0.93 | 0.56 | no, no, no, no, no, no |
| grafana-querydata-impact | 0.1814 | 0.0789 | 0.3086 | 0.2722 | 0.1595 | 0.1637 | 0.44 | 1.70 | 1.50 | 0.88 | 0.90 | no, no, no, no, no, no |
| jackson-serialize | 0.2238 | 0.1639 | 0.2129 | 0.2199 | 0.1416 | 0.2283 | 0.73 | 0.95 | 0.98 | 0.63 | 1.02 | yes, yes, no, yes, no, yes |
| guava-forwarding-delegate | 0.1242 | 0.2122 | 0.7707 | 0.5114 | 0.3877 | 0.3185 | 1.71 | 6.20 | 4.12 | 3.12 | 2.56 | no, no, no, no, no, no |

complete tasks: 9 of 9
native: solved 5/9; TASK cost @5m $1.040; @1h $1.296; STARTUP per cell @5m $0.0648; model requests 59; output tokens 44000
prism_cli: solved 6/9; TASK cost @5m $0.854 (0.821x native; cheaper on 7/9); @1h $1.079 (0.833x); STARTUP per cell @5m $0.0664; model requests 34; output tokens 38594
spannercg_forced: solved 1/9; TASK cost @5m $3.787 (3.641x native; cheaper on 1/9); @1h $4.717 (3.641x); STARTUP per cell @5m $0.0727; model requests 165; output tokens 115038
spannercg_tools_forced: solved 4/9; TASK cost @5m $2.361 (2.270x native; cheaper on 1/9); @1h $3.020 (2.331x); STARTUP per cell @5m $0.0754; model requests 105; output tokens 76398
spannercg_plugin: solved 4/9; TASK cost @5m $1.203 (1.157x native; cheaper on 4/9); @1h $1.461 (1.127x); STARTUP per cell @5m $0.0701; model requests 65; output tokens 56009
spannercg: solved 4/9; TASK cost @5m $1.161 (1.116x native; cheaper on 5/9); @1h $1.415 (1.092x); STARTUP per cell @5m $0.0727; model requests 54; output tokens 56528

site-list scores (impact tasks): mean recall / mean precision / mean F1
native: recall 0.872, precision 0.951, F1 0.871 over 9 tasks
prism_cli: recall 0.990, precision 0.951, F1 0.965 over 9 tasks
spannercg_forced: recall 0.800, precision 0.940, F1 0.829 over 9 tasks
spannercg_tools_forced: recall 0.933, precision 0.953, F1 0.937 over 9 tasks
spannercg_plugin: recall 0.963, precision 0.949, F1 0.948 over 9 tasks
spannercg: recall 0.971, precision 0.951, F1 0.954 over 9 tasks
cells with unknown result (scorer failed): 0 []
