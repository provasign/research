# SpannerCG vs. native Claude Code vs. Prism: does a code graph cut agent cost by 50%?

Run 2026-12-21. Google's SpannerCG announcement (Google Cloud blog, 2026-12-19) says that, in internal A/B
tests on open-source repositories, "SpannerCG allows AI coding agents to use up to 50% fewer tokens and make
up to 65% fewer tool calls". Google has not published the repositories, tasks, model or harness behind that
figure.

We ran SpannerCG on two of our published benchmark beds, against plain Claude Code and against Prism
(our own code-context tool; we have an interest in the outcome, which is why every script, result and
transcript is in this folder).

**Result: the claim did not reproduce on either bed.**

| | native Claude Code | Prism CLI v2.14.0 | SpannerCG 0.1.19 |
|---|---:|---:|---:|
| Run 1: 10 change tasks, SpannerCG as installed | 1.00 | 0.89x | 0.95x (graph used in 0 of 10 cells) |
| Run 1: same tasks, SpannerCG with a graph-first prompt line | 1.00 | | 1.05x (graph used in 4 of 10 cells) |
| Run 2: 9 change-impact questions, SpannerCG forced (search blocked) | 1.00 | 0.82x | **3.64x** |
| Run 2: complete answers (every oracle site found) | 5 of 9 | 6 of 9 | 1 of 9 |
| Run 2: mean recall / mean precision | 0.87 / 0.95 | 0.99 / 0.95 | 0.80 / 0.94 |

Costs are task cost in dollars (startup excluded, see Method), relative to native on the same tasks.

- **As installed, the agent did not use the graph.** In 10 cells it never called `spannercg_explore`.
  SpannerCG's own prompt hook ran on every task, but its 12-16 KB answer exceeds what Claude Code puts
  in the prompt, so the agent saw only a file pointer and a preview. Cost stayed at native level plus a
  larger startup ($0.076 vs. $0.068 per session).
- **Told to use the graph first, the agent called it once on the small tasks and not at all on the large
  ones**, and cost rose to 1.05x native. On the four tasks where it did call the graph, cost was 1.08x-1.39x
  native.
- **Forced to use the graph** (grep, rg, find, Grep and Glob blocked by a hook that points to
  `spannercg_explore`), cost rose to 3.64x native and answers got less complete. On the questions SpannerCG's
  own guide names as its strength ("What breaks if I change the signature of ...?"), each `spannercg_explore`
  answer was 17-27 KB (median 24 KB); a forced session read 25-188 KB of graph answers, carried in the conversation for every later
  request. Only one task came in under native (`jackson-serialize`, 0.95x, one graph call).

What this does **not** show: that Google's numbers are wrong for Google's tasks. Their figure is a best case
("up to") on undisclosed work, and SpannerCG's guide says it is strongest on flow questions ("How does a
payment request reach the database?"), which neither of our beds contains. What it shows is that on
signature-change work and change-impact questions in public repositories, with a current model, the
saving did not appear, and where the graph was used, cost went up.

## Setup

| | |
|---|---|
| Agent | Claude Code 2.1.354, `claude -p`, model `claude-sonnet-5-5` |
| SpannerCG | `@google-cloud/spannercg` 0.1.19 (npm), repository commit `0be8aa4`, run on Node 26 |
| SpannerCG backend | local store (`.spannercg/` in the checkout); no Spanner instance |
| SCIP indexes for SpannerCG | `scip-go` 0.2.10, `scip-python` 0.6.8, `scip-typescript` 0.6.2, `scip-java` 0.12.3; every source document covered on every repository (index output kept per cell in `results.json`, `spannercg_index`) |
| Prism | v2.14.0, CLI only (no MCP), installed by `prism init` with its CLI steering |
| Native | Claude Code with no context tool and no steering files |

### SpannerCG setup, and every way it differs from a default install

1. `spannercg index <checkout> --scip <artifact>`: Google's recommended indexing, with compiler-verified
   references. The SCIP artifact is built per cell by `tools/build-scip.sh`.
2. `spannercg install -t claude -l local --yes`: SpannerCG's own Claude Code installer. It writes
   `.mcp.json`, `.claude/CLAUDE.md` (its steering) and `.claude/settings.json` (tool permission and a
   `UserPromptSubmit` hook running `spannercg prompt-hook`). It ran with a throwaway `HOME`.
3. **Deviation:** `spannercg_explore` is marked `alwaysLoad` so it is in the tool list from the first request
   instead of deferred behind a tool search. Without it, the probe cell never loaded the tool
   (`probes/probe1-three-arms`). Google's own Antigravity config does the same (`"eager": true`).
4. **Deviation:** local store instead of Cloud Spanner. The graph is the same; the agent avoids network
   latency, which can only favour SpannerCG.
5. **Deviation:** the CLI installer, not the Claude Code plugin. The plugin's rule text is nearly identical
   to the steering file the installer writes.
6. Arm `spannercg_first` adds one paragraph before the task, built from sentences in SpannerCG's MCP
   instructions and skill ("Call spannercg_explore FIRST, before Grep or Read ...").
7. Arm `spannercg_forced` adds a PreToolUse hook (`harness/hooks/forced_spannercg_guard.py`) that denies
   Grep, Glob and Bash commands starting with grep/rg/find/ag/ack/git grep, with a message pointing to
   `spannercg_explore` and `spannercg explore`. Read, sed and cat stay allowed. We built the same kind of
   arm for Prism in October 2026 (`prism_forced`).

## Method

- Every cell is a fresh clone at the task's base commit with refs and remote removed, run with
  `DISABLE_PROMPT_CACHING=1`. Cost is reconstructed from per-request token counts at Sonnet 5.5 prices with
  5-minute cache writes (`usage_account.reprice`), so no cell reads another cell's cache. The first
  request's cache write is **startup** (system prompt, tools, steering) and is reported apart; the
  headline is **task cost**, everything after it. Both are in each `results.json` (`repriced`).
- Arms of one task run back to back in a seeded random order.
- Run 1 tasks are scored by the project's own build and tests in Docker (fail-to-pass and no regressions).
- Run 2 tasks are scored as site lists against an oracle built by a compiler-level tool (Spoon for Java,
  the TypeScript and Python checkers): recall = oracle sites found, precision = listed sites in the oracle.
  A cell counts as complete when recall is 1.0. All 702 oracle sites were checked to exist at the pinned
  commits before the run.

## Run 1: change bed, SpannerCG as installed and graph-first

Folder `run1-change-bed-as-installed`. The 32-task change bed (signature changes and renames across
Python, Go, TypeScript and Java, all fixed after the model's training cutoff). Stopped by us after 10 tasks:
the 6 smallest and 4 of the largest, because SpannerCG's graph was almost never called, so the run was not
measuring the graph.

| task | native | prism_cli | spannercg | spannercg_first |
|---|---|---|---|---|
| `seed__click__version_option_kwonly` | solved, $0.0648 | solved, $0.0676 (1.04x) | solved, $0.0580 (0.90x), 0 graph calls | solved, $0.0899 (1.39x), 1 graph call |
| `seed__werkzeug__redirect_kwonly` | solved, $0.0798 | solved, $0.0686 (0.86x) | solved, $0.0672 (0.84x), 0 graph calls | solved, $0.0862 (1.08x), 1 graph call |
| `wide__chi__Routes_Match` | solved, $0.0408 | solved, $0.0266 (0.65x) | solved, $0.0442 (1.08x), 0 graph calls | solved, $0.0552 (1.35x), 1 graph call |
| `seed__rich__stylize_kwonly` | solved, $0.0623 | solved, $0.0549 (0.88x) | solved, $0.0764 (1.23x), 0 graph calls | solved, $0.0770 (1.24x), 0 graph calls |
| `wide__click__Command_invoke` | solved, $0.0939 | solved, $0.0519 (0.55x) | solved, $0.0887 (0.94x), 0 graph calls | solved, $0.0939 (1.00x), 0 graph calls |
| `wide__h3__EventStream_push` | solved, $0.0609 | solved, $0.0493 (0.81x) | solved, $0.0638 (1.05x), 0 graph calls | solved, $0.0848 (1.39x), 1 graph call |
| `wide__werkzeug__HTTPException_get_headers` | solved, $0.0536 | solved, $0.0357 (0.67x) | solved, $0.0335 (0.62x), 0 graph calls | solved, $0.0278 (0.52x), 0 graph calls |
| `wide__jackson-databind__JsonSerializer_isEmpty` | solved, $0.1464 | solved, $0.1389 (0.95x) | solved, $0.1415 (0.97x), 0 graph calls | solved, $0.1669 (1.14x), 0 graph calls |
| `wide__jackson-databind__ContextualDeserializer_createContextual` | solved, $0.1554 | solved, $0.1569 (1.01x) | solved, $0.1262 (0.81x), 0 graph calls | solved, $0.1436 (0.92x), 0 graph calls |
| `wide__jackson-databind__ContextualSerializer_createContextual` | solved, $0.1365 | solved, $0.1413 (1.04x) | solved, $0.1499 (1.10x), 0 graph calls | solved, $0.1123 (0.82x), 0 graph calls |
| **total task cost** | **$0.894** | **$0.792** (**0.89x**) | **$0.850** (**0.95x**) | **$0.938** (**1.05x**) |

Every cell in every arm solved its task. Startup per cell: native $0.068, Prism $0.070, SpannerCG $0.076.
Without the graph being used, the as-installed and graph-first differences from native are agent variance
plus that startup difference; single cells on identical setups vary by 40-70% run to run.

## Run 2: change-impact questions, SpannerCG forced

Folder `run2-impact-suite-forced`. Nine questions of the form "The `X.y` method signature is changing.
List every site in the production source tree that must change", the shape SpannerCG's guide gives as an
example. No edits. Repositories: jackson-databind, guava (Java), typeorm (TypeScript), django (Python),
grafana (Go). Graph calls count `spannercg_explore` tool calls plus `spannercg` shell commands (`explore`, and on guava and
typeorm also `query`, `callers` and `impact`). The 29 `spannercg_explore` answers were 17-27 KB each (median
24 KB); the shell commands returned 0-26 KB.

| task | oracle sites | native | prism_cli | spannercg_forced |
|---|---:|---|---|---|
| `jackson-jsonnode-get` | 8 | R 1.00 / P 1.00, $0.0825 | R 1.00 / P 1.00, $0.0408 (0.49x) | R 1.00 / P 1.00, $0.1676 (2.03x), 5 graph calls |
| `jackson-settable-set` | 22 | R 0.77 / P 1.00, $0.0636 | R 1.00 / P 1.00, $0.0462 (0.73x) | R 0.68 / P 1.00, $0.1728 (2.72x), 5 graph calls |
| `django-quotename` | 35 | R 1.00 / P 0.58, $0.0975 | R 1.00 / P 0.61, $0.1095 (1.12x) | R 0.94 / P 0.62, $0.5778 (5.93x), 14 graph calls |
| `typeorm-driver-escape` | 37 | R 1.00 / P 1.00, $0.0618 | R 1.00 / P 1.00, $0.0357 (0.58x) | R 0.54 / P 1.00, $0.3687 (5.97x), 6 graph calls |
| `jackson-writetypeprefix` | 38 | R 1.00 / P 1.00, $0.0717 | R 1.00 / P 1.00, $0.0457 (0.64x) | R 0.95 / P 1.00, $0.5368 (7.48x), 7 graph calls |
| `grafana-checkhealth-impact` | 59 | R 0.98 / P 1.00, $0.1336 | R 0.98 / P 1.00, $0.1207 (0.90x) | R 0.98 / P 1.00, $0.6714 (5.02x), 5 graph calls |
| `grafana-querydata-impact` | 70 | R 0.93 / P 0.98, $0.1814 | R 0.93 / P 0.94, $0.0789 (0.44x) | R 0.16 / P 0.85, $0.3086 (1.70x), 7 graph calls |
| `jackson-serialize` | 108 | R 1.00 / P 0.99, $0.2238 | R 1.00 / P 1.00, $0.1639 (0.73x) | R 0.99 / P 0.99, $0.2129 (0.95x), 1 graph call |
| `guava-forwarding-delegate` | 325 | R 0.17 / P 1.00, $0.1242 | R 1.00 / P 1.00, $0.2122 (1.71x) | R 0.95 / P 1.00, $0.7707 (6.20x), 14 graph calls |
| **total task cost** | | **$1.040** | **$0.854** (**0.82x**) | **$3.787** (**3.64x**) |

Model requests over the nine tasks: native 59, Prism 34, SpannerCG forced 165. Graph answers read per
forced session: 25-188 KB.

Oracle caveats, which apply to all three arms alike: on `grafana-checkhealth-impact` one site, and on
`grafana-querydata-impact` five sites, were missed by every arm (the oracle likely counts indirect sites);
on `django-quotename` 17 sites were reported by every arm and are not in the oracle, several of them real
callers of `quote_name` (for example `django/db/backends/base/schema.py:quote_name`), so precision on that
task is understated for everyone.

The run had a $30 raw-spend cap (the uncached API bill, 4.3x the repriced cost on this run) and stopped after the
nine impact questions; the ten change tasks planned for the forced arm did not run. One forced change-task
probe is in `probes/probe4-forced-change-task` (`chi`: solved, $0.111 task cost with 2 graph queries,
against native's $0.041 in run 1).

## Prism setup notes

- On grafana, `prism index` reports name-based gaps in the frontend TypeScript (dependencies not
  installed) and one Go build-tool package (`pkg/build/daggerbuild/msi`). Neither is code the two grafana
  questions are about; Prism ran there with `--allow-heuristic`, recorded on those tasks
  (`prism_allow_heuristic`). Every other Prism cell had compiler-backed analysis for all languages.

## Reproduce

From `harness/` in this repository:

```bash
# tools: SpannerCG 0.1.19 under ~/.cache/prism-bench-bin/spannercg-0.1.19 (npm install @google-cloud/spannercg@0.1.19),
# launcher tools/spannercg-launcher.sh as .../spannercg-0.1.19/bin/spannercg, SCIP indexers and tools/build-scip.sh
# under ~/.cache/prism-bench-bin/scip-tools, prism v2.14.0 at $PRISM_INIT_BIN
export SPANNERCG_SCIP_CMD=~/.cache/prism-bench-bin/scip-tools/build-scip.sh PRISM_INIT_BIN=/path/to/prism-v2.14.0
python3 -u runners/run_arms.py --manifest <tools/run1-manifest.json> --out-dir results/run1 \
    --arms native,prism_cli,spannercg,spannercg_first
python3 -u runners/run_arms.py --manifest <tools/run2-manifest.json> --out-dir results/run2 \
    --arms native,prism_cli,spannercg_forced --stop-arm none
```

Runner: `runners/run_arms.py`. Arms: `runners/ab_endtoend_arms.py`. Cell setup, SpannerCG install and
SCIP step, impact scoring: `runners/run_e2e.py` (`_spannercg_setup`, `run_impact_cell`). Forced hook:
`hooks/forced_spannercg_guard.py`. Oracles: `tasks/manual/<task>.json`. Change tasks:
`tasks/e2e/<task>.json`.

## Files

Each run folder holds `results.json` (every cell: cost, repriced cost with startup split, per-request
tokens, tool counts, score, and for SpannerCG cells the index and SCIP coverage output), `run.log`,
`SUMMARY.md`, and `transcripts/` (one Claude Code session per cell).

Transcripts are sanitized by `harness/build/publish_results.py`: they keep the prompt, every assistant
message and tool call, every tool result, and the steering files and hook output the agent saw; they drop
the operator's account records (session context, raw request payloads, prompt snapshots, installed skill
and agent listings), and replace the home directory and user name. Costs do not depend on what was
dropped: per-request token counts are in `results.json`.

## Relation to CodeGraph

SpannerCG's README states it is derived from CodeGraph by Colby Mchenry (MIT), and its LICENSE keeps both
copyright notices. Google's announcement does not mention CodeGraph. `tools/compare_codegraph.py` compares
the two source trees by path, ignoring the Google license header SpannerCG adds to each file:
66 of SpannerCG's 218 code files under `src/` are identical to CodeGraph v1.5.0 apart from that header (95 of
250 counting grammar and query files). The file list is in `tools/codegraph-comparison.txt`.
