# steer-ab-change-2026-12-24

meta: {"manifest": "results/scg-impact9-manifest.json", "tasks": 6, "arms": ["prism_cli_shipped", "prism_cli_shipped_b"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-steer-base", "prism_sha256": "9fefe3c835ea60f7", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "steer-ab-change", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-24 13:26:49"}

| task | prism_cli_shipped task@5m | prism_cli_shipped_b task@5m | prism_cli_shipped_b/prism_cli_shipped | solved (prism_cli_shipped, prism_cli_shipped_b) |
|---|---:|---:|---:|---|
| jackson-serialize | 0.1690 | 0.0880 | 0.52 | yes, yes |
| gin-gonic__gin__pr4698 | 0.0226 | 0.0227 | 1.00 | yes, yes |
| wide__werkzeug__BaseConverter_to_url | 0.0411 | 0.0442 | 1.08 | yes, yes |
| wide__click__Group_get_command | 0.0317 | 0.0272 | 0.86 | yes, yes |
| wide__rich__ProgressColumn_render | 0.0558 | 0.0378 | 0.68 | yes, yes |
| wide__echo__Router_Route | 0.0619 | 0.0759 | 1.23 | yes, yes |

complete tasks: 6 of 6
prism_cli_shipped: solved 6/6; TASK cost @5m $0.382; @1h $0.452; STARTUP per cell @5m $0.0656; model requests 37; output tokens 16648
prism_cli_shipped_b: solved 6/6; TASK cost @5m $0.296 (0.774x prism_cli_shipped; cheaper on 3/6); @1h $0.350 (0.775x); STARTUP per cell @5m $0.0657; model requests 29; output tokens 13729

site-list scores (impact tasks): mean recall / mean precision / mean F1
prism_cli_shipped: recall 1.000, precision 1.000, F1 1.000 over 1 tasks
prism_cli_shipped_b: recall 1.000, precision 1.000, F1 1.000 over 1 tasks
cells with unknown result (scorer failed): 0 []
