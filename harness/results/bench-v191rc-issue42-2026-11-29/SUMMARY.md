# bench-v191rc-issue42-2026-11-29

meta: {"manifest": "/Users/tapabratapal/Projects/provasign/research/harness/results/bench-v191rc-issue42-2026-11-29/manifest-one.json", "tasks": 1, "arms": ["native", "prism_cli"], "ttls": ["nocache"], "model": "claude-sonnet-5-5", "claude_version": "2.1.332 (Claude Code)", "prism_bin": "/Users/tapabratapal/prism-ab-bins/prism-v191rc", "prism_sha256": "6a9b6100ffb34514", "order_seed": "bench-v191rc-issue42-2026-11-29", "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)", "started": "2026-11-29 19:35:18"}

| task | native task@5m | prism task@5m | p/n | native solved | prism solved |
|---|---:|---:|---:|---|---|
| FasterXML__jackson-databind__pr6030 | 0.0742 | 0.0547 | 0.74 | False | False |
| FasterXML__jackson-databind__pr6039 | 0.0603 | 0.0540 | 0.90 | True | True |
| FasterXML__jackson-databind__pr6042 | 0.0884 | 0.1920 | 2.17 | True | True |
| FasterXML__jackson-databind__pr6044 | 0.3423 | 0.2946 | 0.86 | False | False |
| FasterXML__jackson-databind__pr6056 | 0.0638 | 0.0656 | 1.03 | True | True |
| FasterXML__jackson-databind__pr6061 | 0.0474 | 0.0584 | 1.23 | False | False |
| FasterXML__jackson-databind__pr6076 | 0.1866 | 0.2025 | 1.09 | False | False |
| FasterXML__jackson-databind__pr6102 | 0.0817 | 0.0776 | 0.95 | True | True |
| FasterXML__jackson-databind__pr6138 | 0.0585 | 0.0548 | 0.94 | True | True |
| FasterXML__jackson-databind__pr6155 | 0.0568 | 0.0356 | 0.63 | True | True |
| FasterXML__jackson-databind__pr6186 | 0.0344 | 0.0255 | 0.74 | True | True |
| FasterXML__jackson-databind__pr6215 | 0.0461 | 0.0701 | 1.52 | False | False |
| FasterXML__jackson-dataformat-xml__pr885 | 0.0303 | 0.0248 | 0.82 | False | False |
| apache__dubbo__pr16325 | 0.1299 | 0.3227 | 2.48 | False | False |
| apache__dubbo__pr16350 | 0.0307 | 0.0248 | 0.81 | True | True |
| apache__dubbo__pr16391 | 0.0398 | 0.0359 | 0.90 | True | True |
| apache__dubbo__pr16395 | 0.0978 | 0.0733 | 0.75 | False | False |
| colinhacks__zod__pr6129 | 0.0787 | 0.0602 | 0.76 | True | True |
| colinhacks__zod__pr6144 | 0.0401 | 0.0349 | 0.87 | True | True |
| colinhacks__zod__pr6439 | 0.0395 | 0.0204 | 0.52 | True | True |
| colinhacks__zod__pr6500 | 0.1355 | 0.1319 | 0.97 | False | False |
| gin-gonic__gin__pr4698 | 0.0268 | 0.0214 | 0.80 | True | True |
| gin-gonic__gin__pr4702 | 0.0316 | 0.0297 | 0.94 | True | True |
| go-chi__chi__pr1029 | 0.0306 | 0.0341 | 1.12 | True | True |
| go-chi__chi__pr1158 | 0.0362 | 0.0356 | 0.98 | True | True |
| google__gson__pr3059 | 0.0552 | 0.0608 | 1.10 | False | False |
| google__gson__pr3067 | 0.0317 | 0.0229 | 0.72 | True | True |
| google__gson__pr3098 | 0.2584 | 0.2158 | 0.84 | True | True |
| google__gson__pr3112 | 0.0495 | 0.0464 | 0.94 | False | False |
| google__gson__pr3116 | 0.1304 | 0.1047 | 0.80 | False | False |
| honojs__hono__pr5164 | 0.0564 | 0.0464 | 0.82 | True | True |
| honojs__hono__pr5199 | 0.0330 | 0.0292 | 0.89 | True | True |
| honojs__hono__pr5366 | 0.0366 | 0.0288 | 0.79 | True | True |
| honojs__hono__pr5373 | 0.0306 | 0.0241 | 0.79 | True | True |
| labstack__echo__pr3006 | 0.0851 | 0.0500 | 0.59 | True | True |
| pydantic__pydantic__pr13516 | 0.0432 | 0.0397 | 0.92 | False | False |
| urfave__cli__pr2355 | 0.1158 | 0.0685 | 0.59 | True | True |
| urfave__cli__pr2419 | 0.0274 | 0.0226 | 0.83 | True | False |
| urfave__cli__pr2440 | 0.0624 | 0.0547 | 0.88 | True | True |
| urllib3__urllib3__pr3786 | 0.1251 | 0.1345 | 1.07 | False | False |
| urllib3__urllib3__pr5093 | 0.1351 | 0.0791 | 0.59 | False | False |

complete pairs: 41 of 41; prism cheaper on task cost in 32/41
solved: native 26/41, prism 25/41; model requests native 313, prism 314
TASK cost @5m: native $3.164, prism $3.063, prism/native 0.968
TASK cost @1h: native $3.738, prism $3.631, prism/native 0.971
STARTUP per cell @5m: native $0.0651, prism $0.0668 (@1h $0.1042 / $0.1069); reported apart, not a target

## Adjudicated resolve losses (user ruling after reading both transcripts)

- urfave__cli__pr2419: task-inherent — Both arms found command_parse.go:126 in request 1 and changed break->continue; prism kept append(posArgs, firstArg) (a trimmed copy) where native and gold use rargs[0]. Prism's search window showed the rargs[0] idiom and its comment 3 lines above; model choice of variable. (task cost native $None, prism $None; prism calls None; ruled by Topo 2026-11-29 19:29)

resolve losses ruled a prism success: 0/1; prism solved + ruled-success: 25/41
cells with unknown cost: 0 []
cells with unknown result (scorer failed): 0 []
