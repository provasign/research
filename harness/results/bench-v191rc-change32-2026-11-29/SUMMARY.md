# bench-v191rc-change32-2026-11-29

meta: {"manifest": "/Users/tapabratapal/Projects/provasign/research/harness/results/bench-v191rc-change32-2026-11-29/manifest-one.json", "tasks": 1, "arms": ["native", "prism_cli"], "ttls": ["nocache"], "model": "claude-sonnet-5-5", "claude_version": "2.1.332 (Claude Code)", "prism_bin": "/Users/tapabratapal/prism-ab-bins/prism-v191rc", "prism_sha256": "6a9b6100ffb34514", "order_seed": "bench-v191rc-change32-2026-11-29", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-11-29 09:05:53"}

| task | native task@5m | prism task@5m | p/n | native solved | prism solved |
|---|---:|---:|---:|---|---|
| seed__click__version_option_kwonly | 0.0680 | 0.0643 | 0.95 | True | True |
| seed__rich__stylize_kwonly | 0.0645 | 0.0574 | 0.89 | True | True |
| seed__werkzeug__redirect_kwonly | 0.0569 | 0.0506 | 0.89 | True | True |
| seed__werkzeug__run_simple_app_first | 0.1130 | 0.1026 | 0.91 | True | True |
| wide__chi__Routes_Match | 0.0358 | 0.0270 | 0.75 | True | True |
| wide__click__ClickException_format_message | 0.0228 | 0.0340 | 1.49 | True | True |
| wide__click__Command_invoke | 0.0806 | 0.0483 | 0.60 | True | True |
| wide__click__Group_get_command | 0.0309 | 0.0363 | 1.17 | True | True |
| wide__echo__HTTPStatusCoder_StatusCode | 0.0639 | 0.0527 | 0.82 | False | True |
| wide__echo__Router_Route | 0.0555 | 0.0670 | 1.21 | True | True |
| wide__gin__Binding_Name | 0.0633 | 0.0487 | 0.77 | True | True |
| wide__gin__ResponseWriter_Status | 0.0460 | 0.0285 | 0.62 | True | True |
| wide__h3__EventStream_push | 0.1086 | 0.0584 | 0.54 | True | True |
| wide__h3__H3Route_handler | 0.1403 | 0.0848 | 0.60 | True | True |
| wide__hono__ConnInfo_remote | 0.0830 | 0.0664 | 0.80 | True | True |
| wide__hono__Hono_basePath | 0.0806 | 0.0566 | 0.70 | True | True |
| wide__hono__Router_match | 0.1685 | 0.1302 | 0.77 | True | True |
| wide__hono__SetHeadersOptions_append | 0.0824 | 0.0759 | 0.92 | True | True |
| wide__jackson-databind__ContextualDeserializer_createContextual | 0.1417 | 0.1287 | 0.91 | True | True |
| wide__jackson-databind__ContextualSerializer_createContextual | 0.1749 | 0.1450 | 0.83 | True | True |
| wide__jackson-databind__JsonSerializer_isEmpty | 0.1135 | 0.1049 | 0.92 | True | True |
| wide__jackson-databind__ResolvableDeserializer_resolve | 0.1802 | 0.1447 | 0.80 | True | True |
| wide__jackson-databind__SettableBeanProperty_set | 0.1721 | 0.1117 | 0.65 | True | True |
| wide__jackson-databind__TypeDeserializer_forProperty | 0.0989 | 0.1304 | 1.32 | True | True |
| wide__jackson-databind__TypeDeserializer_getTypeInclusion | 0.0821 | 0.1099 | 1.34 | True | True |
| wide__rich__Highlighter_highlight | 0.0526 | 0.0423 | 0.80 | True | True |
| wide__rich__ProgressColumn_render | 0.0702 | 0.0624 | 0.89 | True | True |
| wide__werkzeug__BaseConverter_to_url | 0.0350 | 0.0540 | 1.54 | True | True |
| wide__werkzeug__HTTPException_get_headers | 0.0409 | 0.0482 | 1.18 | True | True |
| wide__werkzeug__Response_get_data | 0.0572 | 0.0532 | 0.93 | True | True |
| wide__zod__ZodRegistry_get | 0.2145 | 0.1185 | 0.55 | True | True |
| wide__zod__ZodTypeInternals_parse | 0.1574 | 0.1147 | 0.73 | True | True |

complete pairs: 32 of 32; prism cheaper on task cost in 25/32
solved: native 31/32, prism 32/32; model requests native 280, prism 234
TASK cost @5m: native $2.956, prism $2.458, prism/native 0.832
TASK cost @1h: native $3.548, prism $2.995, prism/native 0.844
STARTUP per cell @5m: native $0.0649, prism $0.0667 (@1h $0.1039 / $0.1068); reported apart, not a target
cells with unknown cost: 0 []
cells with unknown result (scorer failed): 0 []
