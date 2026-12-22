# spannercg-change32-2026-12-21

meta: {"manifest": "results/seeded32-manifest.json", "tasks": 32, "arms": ["native", "prism_cli", "spannercg", "spannercg_first"], "model": "claude-sonnet-5-5", "claude_version": "2.1.354 (Claude Code)", "prism_bin": "~/prism-ab-bins/prism-v2140", "prism_sha256": "2b07d60b053b7af5", "spannercg_bin": "~/.cache/prism-bench-bin/spannercg-0.1.19/bin/spannercg", "spannercg_scip_cmd": "~/.cache/prism-bench-bin/scip-tools/build-scip.sh", "order_seed": "spannercg-change32-2026-12-21", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-12-21 21:28:16"}

| task | native task@5m | prism_cli task@5m | spannercg task@5m | spannercg_first task@5m | prism_cli/native | spannercg/native | spannercg_first/native | solved (native, prism_cli, spannercg, spannercg_first) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| seed__click__version_option_kwonly | 0.0648 | 0.0676 | 0.0580 | 0.0899 | 1.04 | 0.90 | 1.39 | yes, yes, yes, yes |
| seed__werkzeug__redirect_kwonly | 0.0798 | 0.0686 | 0.0672 | 0.0862 | 0.86 | 0.84 | 1.08 | yes, yes, yes, yes |
| wide__chi__Routes_Match | 0.0408 | 0.0266 | 0.0442 | 0.0552 | 0.65 | 1.08 | 1.35 | yes, yes, yes, yes |
| seed__rich__stylize_kwonly | 0.0623 | 0.0549 | 0.0764 | 0.0770 | 0.88 | 1.23 | 1.24 | yes, yes, yes, yes |
| wide__click__Command_invoke | 0.0939 | 0.0519 | 0.0887 | 0.0939 | 0.55 | 0.94 | 1.00 | yes, yes, yes, yes |
| wide__h3__EventStream_push | 0.0609 | 0.0493 | 0.0638 | 0.0848 | 0.81 | 1.05 | 1.39 | yes, yes, yes, yes |
| wide__werkzeug__HTTPException_get_headers | 0.0536 | 0.0357 | 0.0335 | 0.0278 | 0.67 | 0.62 | 0.52 | yes, yes, yes, yes |
| wide__jackson-databind__JsonSerializer_isEmpty | 0.1464 | 0.1389 | 0.1415 | 0.1669 | 0.95 | 0.97 | 1.14 | yes, yes, yes, yes |
| wide__jackson-databind__ContextualDeserializer_createContextual | 0.1554 | 0.1569 | 0.1262 | 0.1436 | 1.01 | 0.81 | 0.92 | yes, yes, yes, yes |
| wide__jackson-databind__ContextualSerializer_createContextual | 0.1365 | 0.1413 | 0.1499 | 0.1123 | 1.04 | 1.10 | 0.82 | yes, yes, yes, yes |

complete tasks: 10 of 10
native: solved 10/10; TASK cost @5m $0.894; @1h $1.074; STARTUP per cell @5m $0.0682; model requests 86; output tokens 33244
prism_cli: solved 10/10; TASK cost @5m $0.792 (0.885x native; cheaper on 7/10); @1h $0.954 (0.888x); STARTUP per cell @5m $0.0696; model requests 70; output tokens 30205
spannercg: solved 10/10; TASK cost @5m $0.850 (0.950x native; cheaper on 6/10); @1h $1.028 (0.958x); STARTUP per cell @5m $0.0760; model requests 72; output tokens 31212
spannercg_first: solved 10/10; TASK cost @5m $0.938 (1.048x native; cheaper on 4/10); @1h $1.152 (1.073x); STARTUP per cell @5m $0.0762; model requests 75; output tokens 31743
cells with unknown result (scorer failed): 0 []
