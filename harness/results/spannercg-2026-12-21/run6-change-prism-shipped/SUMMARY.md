# prism-shipped-change-2026-12-22

meta: {"manifest": "results/scg-change10-manifest.json", "tasks": 10, "arms": ["native", "prism_cli", "prism_cli_shipped"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2140", "prism_sha256": "2b07d60b053b7af5", "spannercg_bin": null, "spannercg_scip_cmd": null, "order_seed": "spannercg-change32-2026-12-21", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-22 12:04:11", "seeded_from": "scg-followup-change-2026-12-22"}

| task | native task@5m | prism_cli task@5m | prism_cli_shipped task@5m | prism_cli/native | prism_cli_shipped/native | solved (native, prism_cli, prism_cli_shipped) |
|---|---:|---:|---:|---:|---:|---|
| seed__click__version_option_kwonly | 0.0648 | 0.0676 | 0.0576 | 1.04 | 0.89 | yes, yes, yes |
| seed__werkzeug__redirect_kwonly | 0.0798 | 0.0686 | 0.0512 | 0.86 | 0.64 | yes, yes, yes |
| wide__chi__Routes_Match | 0.0408 | 0.0266 | 0.0318 | 0.65 | 0.78 | yes, yes, yes |
| seed__rich__stylize_kwonly | 0.0623 | 0.0549 | 0.0868 | 0.88 | 1.39 | yes, yes, yes |
| wide__click__Command_invoke | 0.0939 | 0.0519 | 0.0441 | 0.55 | 0.47 | yes, yes, yes |
| wide__h3__EventStream_push | 0.0609 | 0.0493 | 0.0625 | 0.81 | 1.03 | yes, yes, yes |
| wide__werkzeug__HTTPException_get_headers | 0.0536 | 0.0357 | 0.0395 | 0.67 | 0.74 | yes, yes, yes |
| wide__jackson-databind__JsonSerializer_isEmpty | 0.1464 | 0.1389 | 0.1159 | 0.95 | 0.79 | yes, yes, yes |
| wide__jackson-databind__ContextualDeserializer_createContextual | 0.1554 | 0.1569 | 0.1719 | 1.01 | 1.11 | yes, yes, yes |
| wide__jackson-databind__ContextualSerializer_createContextual | 0.1365 | 0.1413 | 0.1189 | 1.04 | 0.87 | yes, yes, yes |

complete tasks: 10 of 10
native: solved 10/10; TASK cost @5m $0.894; @1h $1.074; STARTUP per cell @5m $0.0682; model requests 86; output tokens 33244
prism_cli: solved 10/10; TASK cost @5m $0.792 (0.885x native; cheaper on 7/10); @1h $0.954 (0.888x); STARTUP per cell @5m $0.0696; model requests 70; output tokens 30205
prism_cli_shipped: solved 10/10; TASK cost @5m $0.780 (0.872x native; cheaper on 7/10); @1h $0.949 (0.884x); STARTUP per cell @5m $0.0700; model requests 71; output tokens 27648
cells with unknown result (scorer failed): 0 []
