# SpannerCG vs. native Claude Code vs. Prism: does a code graph cut agent cost by 50%?

Runs 2026-12-21 to 2026-12-24. Google's SpannerCG announcement (Google Cloud blog, 2026-12-19) says that, in internal A/B
tests on open-source repositories, "SpannerCG allows AI coding agents to use up to 50% fewer tokens and make
up to 65% fewer tool calls". Google has not published the repositories, tasks, model or harness behind that
figure.

We ran SpannerCG on two of our published benchmark beds, against plain Claude Code and against Prism
(our own code-context tool; we have an interest in the outcome, which is why every script, result and
transcript is in this folder).

**Result: the claim did not reproduce on either bed.**

| | native Claude Code | Prism CLI, as shipped | SpannerCG 0.1.19 |
|---|---:|---:|---:|
| Run 1: 10 change tasks, SpannerCG as installed | 1.00 | 0.87x (v2.14.0) | 0.95x (graph used in 0 of 10 cells) |
| Run 1: same tasks, SpannerCG with a graph-first prompt line | 1.00 | | 1.05x (graph used in 4 of 10 cells) |
| Run 4: same tasks, SpannerCG's Claude Code plugin | 1.00 | | 1.03x (graph used in 3 of 10 cells) |
| Run 3: 9 change-impact questions, SpannerCG as installed | 1.00 | 1.02x (v2.14.0) | 1.12x (graph used in 0 of 9 cells) |
| Run 3: same questions, SpannerCG's Claude Code plugin (its skill barred by the task prompt, see run 3) | 1.00 | | 1.16x (graph used in 0 of 9 cells) |
| Run 2: same questions, SpannerCG forced (search blocked), `explore` only | 1.00 | | **3.64x** |
| Run 3: same questions, forced, with its `callers` and `impact` tools switched on | 1.00 | | **2.27x** |
| Run 7: same questions, three sessions each, Prism after a fix | 1.00 | 0.76x (v2.15.1 code) | not run |

**Read the ratios on the nine questions with care (added 2026-12-24).** Runs 2, 3 and 5 share one native
session per question. On `guava-forwarding-delegate` that session stopped early: it found 17% of the sites
for $0.124. Three later native sessions found 98-100% and cost $0.278 to $0.444. The cheap session makes
every other setup look dearer. The same runs without that question:

| | all 9 questions | without guava |
|---|---:|---:|
| Prism v2.14.0, as shipped | 1.02x | 0.84x |
| Prism v2.14.0, harness wording | 0.82x | 0.70x |
| SpannerCG as installed (graph never called) | 1.12x | 0.92x |
| SpannerCG plugin (graph never called) | 1.16x | 0.89x |
| SpannerCG forced, with `callers` and `impact` | 2.27x | 2.02x |
| SpannerCG forced, `explore` only | 3.64x | 3.29x |

The conclusion about the graph stands: on these questions, both setups that used it cost at least twice
native. SpannerCG was not rerun with three sessions per question; Prism was (run 7), so 0.76x must not be set against SpannerCG's
single-session figures.

On the nine change-impact questions, one session each (runs 2, 3 and 5):

| | native | Prism CLI, as shipped | SpannerCG as installed | SpannerCG plugin | forced, `explore` only | forced + `callers`/`impact` |
|---|---:|---:|---:|---:|---:|---:|
| complete answers (every oracle site found) | 5 of 9 | 7 of 9 | 4 of 9 | 4 of 9 | 1 of 9 | 4 of 9 |
| mean recall / mean precision | 0.87 / 0.95 | 0.99 / 0.95 | 0.97 / 0.95 | 0.96 / 0.95 | 0.80 / 0.94 | 0.93 / 0.95 |
| model requests | 59 | 54 | 54 | 65 | 165 | 105 |

Costs are task cost in dollars (startup excluded, see Method), relative to native on the same tasks.
The Prism column is Prism as `prism init --interface cli` sets it up (runs 5 and 6, 2026-12-22). Runs 1
and 2 ran Prism with a steering text written in the harness; with that text it measured 0.89x on the
change tasks and 0.82x on the impact questions (6 of 9 complete, 34 model requests). Both are reported
below; the shipped setup is the one a user gets.
SpannerCG came in below native only where the graph was never called: as installed on the change tasks
(0.95x), and as installed and as a plugin on the impact questions once guava is left out (0.92x and 0.89x).
Those are search sessions, so the difference from native is agent variance. An earlier version of this
page said no SpannerCG setup came in below native on the impact questions; that held only with the guava
session included.

- **As installed, the agent did not use the graph.** In 10 cells it never called `spannercg_explore`.
  SpannerCG's own prompt hook ran on every task, but its 12-16 KB answer exceeds what Claude Code puts
  in the prompt, so the agent saw only a file pointer and a preview. Cost stayed at native level plus a
  larger startup ($0.076 vs. $0.068 per session).
- **Told to use the graph first, the agent called it once on the small tasks and not at all on the large
  ones**, and cost rose to 1.05x native. On the four tasks where it did call the graph, cost was 1.08x-1.39x
  native.
- **With the plugin instead of the installer** (run 4, run 3), the result is the same: the graph is called
  in 3 of 19 cells, and cost is 1.03x and 1.16x native (0.89x without guava). On the change tasks the skill is listed and never
  invoked. On the impact questions the task prompt rules skills out (see run 3), so that half tests only
  the plugin's MCP server and its instructions.
- **On the change-impact questions, as installed and not forced** (run 3), the agent never called the graph
  and cost 1.12x native (0.92x without guava).
- **Forced, with SpannerCG's `callers` and `impact` tools switched on** (run 3; they are off by default),
  cost was 2.27x native, down from 3.64x with `explore` alone, and recall rose from 0.80 to 0.93. These
  tools fit the question better: one `callers` answer is a few KB, not 24 KB. It is still more than
  twice native, and cheaper than native on 1 question of 9.
- **Forced to use the graph, `explore` only** (grep, rg, find, Grep and Glob blocked by a hook that points to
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
| SpannerCG backend | local store (`.spannercg/` in the checkout); no Spanner instance. Checked against Spanner Omni afterwards: same answers (see below) |
| SCIP indexes for SpannerCG | `scip-go` 0.2.10, `scip-python` 0.6.8, `scip-typescript` 0.6.2, `scip-java` 0.12.3; every source document covered on every repository (index output kept per cell in `results.json`, `spannercg_index`) |
| Prism | v2.14.0 in runs 1 to 6, CLI only (no MCP); later builds in runs 7 and 8, named there. Two setups: arm `prism_cli_shipped` (runs 5 and 6) is `prism init --interface cli` untouched; arm `prism_cli` (runs 1 and 2) is `prism init` with the steering text replaced by the harness's CLI wording (see Prism setup notes) |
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
4. **Deviation:** local store instead of a Spanner backend. SpannerCG's guides document two backends, Cloud
   Spanner and a local Spanner Omni container; the local store is what `spannercg index` builds when
   neither is configured, and the guides do not describe serving from it. Its code says the Spanner read
   path replays the same algorithms ("exact semantics"). We checked that on 2026-12-22 by replaying every
   recorded graph query against Spanner Omni: no answer differs in substance (see "Local store vs. Spanner
   Omni").
5. **Deviation:** runs 1 and 2 use the CLI installer, not the Claude Code plugin the guide recommends for
   teams with a shared instance. The two differ: the installer writes a steering file and a prompt hook;
   the plugin ships a skill and no hook. Runs 3 and 4 add a plugin arm (item 9).
6. Arm `spannercg_first` adds one paragraph before the task, built from sentences in SpannerCG's MCP
   instructions and skill ("Call spannercg_explore FIRST, before Grep or Read ...").
7. Arm `spannercg_forced` adds a PreToolUse hook (`harness/hooks/forced_spannercg_guard.py`) that denies
   Grep, Glob and Bash commands starting with grep/rg/find/ag/ack/git grep, with a message pointing to
   `spannercg_explore` and `spannercg explore`. Read, sed and cat stay allowed. We built the same kind of
   arm for Prism in October 2026 (`prism_forced`). The block is not airtight: agents also searched with
   `awk` and small scripts, which it allows.
8. Arm `spannercg_tools_forced` (run 3) is the forced arm with `SPANNERCG_MCP_TOOLS=explore,callers,impact`
   on the MCP server, so `spannercg_callers` and `spannercg_impact` are offered next to `spannercg_explore`,
   and the hook's message names all three. SpannerCG's default exposes `explore` only.
9. Arm `spannercg_plugin` (runs 3 and 4) replaces step 2 with SpannerCG's Claude Code plugin at commit
   `0be8aa4`, loaded with `--plugin-dir`: its two skills, no steering file, no prompt hook, nothing forced.
   Two changes to the plugin as shipped: its MCP command (`npx -y @google-cloud/spannercg@0.1.19`) points
   at the pinned launcher (`tools/spannercg-plugin.claude-plugin.json`), and the server is passed with
   `--mcp-config` and `alwaysLoad`, because every cell runs `--strict-mcp-config` to keep the operator's
   own connectors out, which would also drop a plugin-declared server.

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

## Run 3: change-impact questions, three more SpannerCG setups (2026-12-22)

Folder `run3-impact-followup`. The same nine questions and the same native, Prism and `spannercg_forced`
cells as run 2 (copied in; their transcripts are in `run2-impact-suite-forced`), plus three new arms. "graph:"
lists MCP calls by tool, and `spannercg` shell commands as "shell".

| task | oracle sites | spannercg_tools_forced | spannercg_plugin | spannercg (as installed) |
|---|---:|---|---|---|
| `jackson-jsonnode-get` | 8 | R 1.00 / P 1.00, $0.1663 (2.01x), graph: 4 callers, 2 explore | R 1.00 / P 1.00, $0.0767 (0.93x), graph: 0 | R 0.88 / P 1.00, $0.0671 (0.81x), graph: 0 |
| `jackson-settable-set` | 22 | R 0.95 / P 1.00, $0.1901 (2.99x), graph: 1 callers, 1 impact, 4 explore | R 0.77 / P 1.00, $0.0666 (1.05x), graph: 0 | R 0.95 / P 1.00, $0.0750 (1.18x), graph: 0 |
| `django-quotename` | 35 | R 0.91 / P 0.64, $0.5201 (5.33x), graph: 2 callers, 5 explore, 1 impact, 1 shell | R 1.00 / P 0.58, $0.0993 (1.02x), graph: 0 | R 1.00 / P 0.58, $0.0938 (0.96x), graph: 0 |
| `typeorm-driver-escape` | 37 | R 1.00 / P 1.00, $0.1308 (2.12x), graph: 1 callers, 1 explore | R 1.00 / P 1.00, $0.0730 (1.18x), graph: 0 | R 1.00 / P 1.00, $0.0700 (1.13x), graph: 0 |
| `jackson-writetypeprefix` | 38 | R 1.00 / P 1.00, $0.1230 (1.71x), graph: 1 callers, 2 explore | R 1.00 / P 1.00, $0.0748 (1.04x), graph: 0 | R 1.00 / P 1.00, $0.0697 (0.97x), graph: 0 |
| `grafana-checkhealth-impact` | 59 | R 0.88 / P 1.00, $0.2274 (1.70x), graph: 2 callers, 4 explore | R 0.98 / P 1.00, $0.1241 (0.93x), graph: 0 | R 0.98 / P 1.00, $0.0747 (0.56x), graph: 0 |
| `grafana-querydata-impact` | 70 | R 0.67 / P 0.94, $0.2722 (1.50x), graph: 5 callers, 3 explore, 1 shell | R 0.93 / P 0.97, $0.1595 (0.88x), graph: 0 | R 0.93 / P 0.98, $0.1637 (0.90x), graph: 0 |
| `jackson-serialize` | 108 | R 1.00 / P 1.00, $0.2199 (0.98x), graph: 1 callers, 1 shell | R 0.98 / P 0.99, $0.1416 (0.63x), graph: 0 | R 1.00 / P 0.99, $0.2283 (1.02x), graph: 0 |
| `guava-forwarding-delegate` | 325 | R 0.97 / P 1.00, $0.5114 (4.12x), graph: 1 callers, 1 impact, 1 explore, 5 shell | R 1.00 / P 1.00, $0.3877 (3.12x), graph: 0 | R 1.00 / P 1.00, $0.3185 (2.56x), graph: 0 |
| **total task cost** | | **$2.361** (**2.27x**) | **$1.203** (**1.16x**) | **$1.161** (**1.12x**) |

- **Limit of the plugin arm on these questions.** The impact suite's prompt, the same for every arm, says
  "Do not use the network, other repository copies, benchmark files, git history, saved answers, memory,
  skills, or delegated agents." The plugin's steering is a skill, so in this run the agent could not use
  it (one session says so: "the instructions rule out skills and memory"). What remained of the plugin is
  its MCP server, whose instructions still say "Use `spannercg_explore` BEFORE `Read` or `Grep`", with the
  tool resident. Run 4's prompt has no such line; there the skill was listed and not invoked in 10 of 10
  sessions, and the graph was called in 3. The installer arm has no skill and is not affected.
- The plugin and as-installed arms never called the graph; they are grep sessions with SpannerCG's startup
  on top, and their differences from native are agent variance. On `guava-forwarding-delegate` the native
  cell stopped early (R 0.17) at low cost, which makes every other arm's ratio on that task look high.
- With `callers` and `impact` available, the forced agent used them once or twice per session and then
  went back to `explore` and file reads. Where the graph's own answer is complete, that worked
  (`jackson-writetypeprefix`: one `callers` call, 7.48x down to 1.71x). Where it is not, the answer got
  worse (`grafana-checkhealth-impact`: R 0.98 down to 0.88) or the agent searched with `awk`
  (`typeorm-driver-escape`).

Google's claim is stated in tokens and tool calls, not dollars. Over the nine questions:

| arm | model requests | tool calls | input tokens processed | output tokens |
|---|---:|---:|---:|---:|
| native | 59 (1.00x) | 56 (1.00x) | 2,150,241 (1.00x) | 44,000 (1.00x) |
| prism_cli | 34 (0.58x) | 26 (0.46x) | 1,305,808 (0.61x) | 38,594 (0.88x) |
| spannercg_forced | 165 (2.80x) | 208 (3.71x) | 11,751,127 (5.47x) | 115,038 (2.61x) |
| spannercg_tools_forced | 105 (1.78x) | 124 (2.21x) | 5,704,652 (2.65x) | 76,398 (1.74x) |
| spannercg_plugin | 65 (1.10x) | 61 (1.09x) | 2,566,788 (1.19x) | 56,009 (1.27x) |
| spannercg (as installed) | 54 (0.92x) | 49 (0.88x) | 2,149,802 (1.00x) | 56,528 (1.28x) |

## Run 4: change bed, SpannerCG's plugin (2026-12-22)

Folder `run4-change-plugin`. The ten change tasks of run 1 with the plugin arm added; the other arms' cells
are run 1's (transcripts in `run1-change-bed-as-installed`).

| task | spannercg_plugin |
|---|---|
| `seed__click__version_option_kwonly` | solved, $0.0670 (1.03x), 1 graph call |
| `seed__werkzeug__redirect_kwonly` | solved, $0.0560 (0.70x), 0 graph calls |
| `wide__chi__Routes_Match` | solved, $0.0595 (1.46x), 1 graph call |
| `seed__rich__stylize_kwonly` | solved, $0.0985 (1.58x), 1 graph call |
| `wide__click__Command_invoke` | solved, $0.0789 (0.84x), 0 graph calls |
| `wide__h3__EventStream_push` | solved, $0.0644 (1.06x), 0 graph calls |
| `wide__werkzeug__HTTPException_get_headers` | solved, $0.0294 (0.55x), 0 graph calls |
| `wide__jackson-databind__JsonSerializer_isEmpty` | solved, $0.1365 (0.93x), 0 graph calls |
| `wide__jackson-databind__ContextualDeserializer_createContextual` | solved, $0.1762 (1.13x), 0 graph calls |
| `wide__jackson-databind__ContextualSerializer_createContextual` | solved, $0.1585 (1.16x), 0 graph calls |
| **total task cost** | **$0.925** (**1.03x** native) |

Tokens processed 1.00x native, tool calls 0.85x, model requests 0.88x. The plugin's skill was listed in
every session and invoked in none. Two attempts at one cell failed before any model call (the Maven build
behind the SCIP index could not reach Maven Central); they are in `errors/` and were rerun.

## Runs 5 and 6: Prism as shipped (2026-12-22)

Folders `run5-impact-prism-shipped` and `run6-change-prism-shipped`. Arm `prism_cli_shipped`:
`prism init --interface cli --harness claude --yes`, then `prism index`, nothing else. The steering block
in `CLAUDE.md` is the one Prism ships ("You MUST use prism, not grep/rg/find, whenever you search for
source code ..."); the harness checks that it is that block and that no MCP server is configured. The
native and `prism_cli` cells are those of runs 1 and 2 (transcripts in those folders), so the comparison
with native is across two days.

| | native | Prism, harness wording (`prism_cli`) | Prism as shipped (`prism_cli_shipped`) |
|---|---:|---:|---:|
| 10 change tasks: solved | 10 | 10 | 10 |
| 10 change tasks: task cost | $0.894 | $0.792 (0.89x) | $0.780 (0.87x) |
| 10 change tasks: model requests / tool calls | 86 / 93 | 70 / 68 | 71 / 70 |
| 9 impact questions: complete answers | 5 | 6 | 7 |
| 9 impact questions: mean recall / mean precision | 0.87 / 0.95 | 0.99 / 0.95 | 0.99 / 0.95 |
| 9 impact questions: task cost | $1.040 | $0.854 (0.82x) | $1.058 (1.02x) |
| 9 impact questions: model requests / tool calls | 59 / 56 | 34 / 26 | 54 / 46 |
| 9 impact questions: input tokens processed | 2,150,241 | 1,305,808 (0.61x) | 2,168,496 (1.01x) |
| both beds: task cost | $1.935 | $1.645 (0.85x) | $1.839 (0.95x) |

Per task, `prism_cli_shipped`:

| impact question | result | change task | result |
|---|---|---|---|
| `jackson-jsonnode-get` | R 1.00 / P 1.00, $0.0394 (0.48x) | `seed__click__version_option_kwonly` | solved, $0.0576 (0.89x) |
| `jackson-settable-set` | R 1.00 / P 1.00, $0.0451 (0.71x) | `seed__werkzeug__redirect_kwonly` | solved, $0.0512 (0.64x) |
| `django-quotename` | R 1.00 / P 0.58, $0.1102 (1.13x) | `wide__chi__Routes_Match` | solved, $0.0318 (0.78x) |
| `typeorm-driver-escape` | R 1.00 / P 1.00, $0.0374 (0.61x) | `seed__rich__stylize_kwonly` | solved, $0.0868 (1.39x) |
| `jackson-writetypeprefix` | R 1.00 / P 1.00, $0.0471 (0.66x) | `wide__click__Command_invoke` | solved, $0.0441 (0.47x) |
| `grafana-checkhealth-impact` | R 0.98 / P 1.00, $0.1841 (1.38x) | `wide__h3__EventStream_push` | solved, $0.0625 (1.03x) |
| `grafana-querydata-impact` | R 0.93 / P 0.98, $0.1479 (0.82x) | `wide__werkzeug__HTTPException_get_headers` | solved, $0.0395 (0.74x) |
| `jackson-serialize` | R 1.00 / P 1.00, $0.1603 (0.72x) | `wide__jackson-databind__JsonSerializer_isEmpty` | solved, $0.1159 (0.79x) |
| `guava-forwarding-delegate` | R 1.00 / P 1.00, $0.2870 (2.31x) | `wide__jackson-databind__ContextualDeserializer_createContextual` | solved, $0.1719 (1.11x) |
| | | `wide__jackson-databind__ContextualSerializer_createContextual` | solved, $0.1189 (0.87x) |

- **Change tasks: no difference** between the two steering texts (0.87x and 0.89x).
- **Impact questions: the same answers at a higher cost.** As shipped, Prism found the same share of
  sites and cost 1.02x native, against 0.82x with the harness wording. The difference is in three
  sessions. On `grafana-checkhealth-impact` neither Prism session ran `change-impact` (the bare name
  `CheckHealth` matches 50 symbols); the harness-wording session then used `grep`, and the shipped
  session, told not to, ran `prism search` ten times and filtered its output. On
  `grafana-querydata-impact` the shipped session searched first and ran `change-impact` fifth; the
  harness-wording session ran it first and answered. On `guava-forwarding-delegate` the shipped session
  ran `change-impact` from `/tmp`, got an error, and repeated it. Prism was the first tool in all 19
  shipped sessions.
- Nine sessions per arm, one run each; single sessions vary by 40-70% run to run, so the gap between the
  two Prism setups on the impact questions is not established. What the run does establish is that the
  shipped setup did not show a cost saving on these nine questions on this day. It was cheaper than
  native on 6 of the 9. Run 7 repeats the questions three times and explains the guava result.
- The Mac running the benchmark slept twice during run 6 (67 minutes inside `wide__h3__EventStream_push`).
  Sessions resumed where they stopped; with prompt caching off, cost does not depend on elapsed time.
  Wall-clock times for that run are not usable.

## Run 7: the impact questions three times, Prism after a fix (2026-12-23 and 2026-12-24)

Folder `run7-impact-prism-fixed`. Run 5's 1.02x rested on one session per question, so we ran the nine
questions three times per setup. Guava went first, on Prism v2.15.0 (`guava-v2.15.0-r1` to `-r3`), and the
transcripts showed a bug in Prism: since v0.87.32, an answer too long for the agent's shell output was
shortened in a way that dropped most callers' names and kept only line numbers. On
`ForwardingObject.delegate` 79 of 374 methods were still named, and agents wrote scripts to rebuild the
rest. We fixed it and ran the rest on the fixed build (commit `e27b5e3`, released as v2.15.1).

Task cost is the total of three sessions. The native guava sessions are those of 2026-12-23; the fix does not touch
them.

| question | native | Prism, harness wording | Prism as shipped |
|---|---:|---:|---:|
| `jackson-jsonnode-get` | $0.227 | $0.122 (0.54x) | $0.104 (0.46x) |
| `jackson-settable-set` | $0.259 | $0.137 (0.53x) | $0.131 (0.51x) |
| `django-quotename` | $0.316 | $0.342 (1.08x) | $0.348 (1.10x) |
| `typeorm-driver-escape` | $0.238 | $0.110 (0.46x) | $0.105 (0.44x) |
| `jackson-writetypeprefix` | $0.242 | $0.143 (0.59x) | $0.142 (0.59x) |
| `grafana-checkhealth-impact` | $0.403 | $0.342 (0.85x) | $0.486 (1.21x) |
| `grafana-querydata-impact` | $0.430 | $0.445 (1.03x) | $0.546 (1.27x) |
| `jackson-serialize` | $0.659 | $0.647 (0.98x) | $0.607 (0.92x) |
| `guava-forwarding-delegate` | $1.072 | $0.519 (0.48x) | $0.458 (0.43x) |
| **total** | **$3.846** | **$2.807 (0.73x)** | **$2.927 (0.76x)** |
| complete answers | 18 of 27 | 21 of 27 | 21 of 27 |
| mean recall / mean precision | 0.980 / 0.950 | 0.990 / 0.953 | 0.989 / 0.952 |
| model requests | 199 | 116 | 127 |

- **On v2.15.0, before the fix**, guava alone cost $0.775 (0.72x) with the harness wording and $0.895
  (0.84x) as shipped, and 2 of 3 and 0 of 3 answers were complete. After it, all six were.
- **These questions are no longer an independent test of Prism.** We found the bug by reading sessions
  from this bed and then measured the fix on the same bed. Without guava, the shipped setup is 0.89x.
- **Prism as shipped cost more than native on three questions**: both grafana ones and `django-quotename`.
  On grafana `CheckHealth` it never ran `change-impact`; run 8 looks at that.

## Run 8: the order of Prism's instructions (2026-12-24)

Folder `run8-prism-steering-order`. No native or SpannerCG sessions. It compares two versions of the
instructions `prism init --interface cli` writes, on otherwise identical builds. The current text
(`prism_cli_shipped`) lists the search commands first and the change-impact rule after them. The new text
(`prism_cli_shipped_b`) puts the change-impact rule first and says to run Prism from the repository root.
Sessions of the two texts alternate per task. Both builds also write a shared folder path once in long
answers, which v2.15.1 does not.

| | sessions per text | current text | new text |
|---|---:|---:|---:|
| `grafana-checkhealth-impact` | 3 | $0.474 | $0.335 (0.71x) |
| `grafana-querydata-impact` | 3 | $0.569 | $0.518 (0.91x) |
| four change tasks and one bug fix | 1 each | $0.213, 5 of 5 solved | $0.208 (0.98x), 5 of 5 solved |
| `jackson-serialize` | 1 | $0.169, complete | $0.088 (0.52x), complete |

- `change-impact` ran in 3 of 3 `CheckHealth` sessions with the new text and in none with the current one.
- On the grafana questions both texts missed 18 sites in total; the new text listed 2 wrong sites, the
  current text none.
- The new text shipped in v2.15.2. It was written after reading grafana sessions from run 7, so this is a
  check on the case it was written for. It says nothing about cost against native.

## Local store vs. Spanner Omni

Folder `omni-check`. No model calls. Every graph query the forced agents made in run 2 that can be replayed
on its own (58: 29 `spannercg_explore` tool calls and 29 shell commands) was run again against two builds
of the same graph, in a Linux container, from the same checkout and SCIP artifact:

- **local**: `spannercg index --scip` with no backend configured, as in the benchmark;
- **Omni**: Spanner Omni `2026.r4-lts.1` (developer edition, single server, in Docker), set up the way the
  guide describes: `spannercg setup --backend omni`, then `census` and `index --scip --store-source` from a
  "platform" checkout, then queries from a second checkout that has no `.spannercg/` and carries only
  `spannercg.json` (`callers`, `impact` and `query` need `--repo` there).

| query type | queries | Omni answer vs. local-store answer |
|---|---:|---|
| `explore` | 47 | 44 identical; 3 differ in one banner line (a file count: `census` excluded 22 django files) |
| `callers` | 4 | 4 identical |
| `impact` | 3 | 3 identical |
| `query` | 4 | 3 identical; 1 (`--json`) differs only in index timestamps |

The 29 answers the benchmark recorded whole are also byte-identical to the local replay, so the recorded
sessions reproduce. `comparison.txt` lists every query; `<repo>/replay.json` holds both answers. Not
covered: latency, and features that need several repositories on one instance; neither changes what the
agent reads for these questions.

## What `callers` and `impact` return with no agent

`omni-check/ceiling.py` runs SpannerCG's own `callers` and `impact` commands on each question's target and
scores the listed symbols against the oracle (a site is `<file>:<enclosing symbol>`, matched as text, so
this is approximate). The best single command per question:

| task | command | oracle sites found | precision | answer |
|---|---|---:|---:|---:|
| `jackson-jsonnode-get` | `impact get --depth 1` | 8 of 8 | 0.10 | 7 KB |
| `jackson-settable-set` | `impact set --depth 1` | 22 of 22 | 0.59 | 3 KB |
| `jackson-writetypeprefix` | `impact writeTypePrefix --depth 1` | 38 of 38 | 0.97 | 4 KB |
| `jackson-serialize` | `impact serialize --depth 2` | 108 of 108 | 0.60 | 16 KB |
| `guava-forwarding-delegate` | `impact ForwardingObject.delegate --depth 2` | 320 of 325 | 0.99 | 12 KB |
| `grafana-checkhealth-impact` | `impact CheckHealth --depth 1` | 49 of 59 | 0.78 | 5 KB |
| `grafana-querydata-impact` | `impact QueryData --depth 1` | 46 of 70 | 0.77 | 5 KB |
| `django-quotename` | `impact BaseDatabaseOperations.quote_name --depth 2` | 24 of 35 | 0.86 | 1 KB |
| `typeorm-driver-escape` | `impact escape --depth 1` | 19 of 37 | 0.42 | 3 KB |

On five questions one compact answer holds all or nearly all the sites; on four the graph holds half to
five-sixths of them. The commands match mostly by bare method name: `impact get` lists every method named
`get`, and the qualified form (`JsonNode.get`, `Driver.escape`) returned nothing useful on the jackson and
typeorm targets. So these tools can beat `explore` on this kind of question, which run 3 shows (2.27x
against 3.64x), but an agent has to pick the right name and depth and still filter the list. Full output:
`omni-check/ceiling.txt`.

## Prism setup notes

- **Deviation from a default install: the steering text.** The `prism_cli` arm runs
  `prism init --harness claude --yes` and `prism index`, removes `.mcp.json`, and replaces the steering
  block `prism init` wrote in `CLAUDE.md` with the harness's own CLI wording (`CLI_STEERING` in
  `runners/run_e2e.py` at commit `80940590`, since removed; the text is in every Prism transcript). That wording is Prism's MCP steering block
  with the MCP route replaced by shell commands. It is not the block `prism init --interface cli` writes.
  Both tell the agent to run `prism change-impact` first on a rename or signature change; the shipped CLI
  block states it as "MUST" and the harness block does not. SpannerCG ran with the steering its
  installer and plugin ship, plus the deviations listed under Setup. Runs 5 and 6 therefore ran Prism
  with its shipped block (arm `prism_cli_shipped`), and the summary table uses those figures.

- On grafana, `prism index` reports name-based gaps in the frontend TypeScript (dependencies not
  installed) and one Go build-tool package (`pkg/build/daggerbuild/msi`). Neither is code the two grafana
  questions are about; Prism ran there with `--allow-heuristic`, recorded on those tasks
  (`prism_allow_heuristic`). Every other Prism cell had compiler-backed analysis for all languages.

## Reproduce

Use the harness at commit `80940590` for these runs. After it, the harness wording (`CLI_STEERING`) was
removed so that it cannot be measured by mistake again: the arm `prism_cli` is now what `prism init
--interface cli` writes (here `prism_cli_shipped`), and `prism_cli_b` is the same on a second build (here
`prism_cli_shipped_b`).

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
# runs 3 and 4: the plugin/ directory of cloudspannerecosystem/spannercg at 0be8aa4, with
# tools/spannercg-plugin.claude-plugin.json as its .claude-plugin/plugin.json, at $SPANNERCG_PLUGIN_DIR
python3 -u runners/run_arms.py --manifest <tools/run3-manifest.json> --out-dir results/run3 --stop-arm none \
    --arms native,prism_cli,spannercg_forced,spannercg_tools_forced,spannercg_plugin,spannercg
python3 -u runners/run_arms.py --manifest <tools/run4-manifest.json> --out-dir results/run4 --stop-arm none \
    --arms native,prism_cli,spannercg,spannercg_first,spannercg_plugin
# runs 5 and 6: Prism as shipped
python3 -u runners/run_arms.py --manifest <tools/run5-manifest.json> --out-dir results/run5 --stop-arm none \
    --arms native,prism_cli,prism_cli_shipped
python3 -u runners/run_arms.py --manifest <tools/run6-manifest.json> --out-dir results/run6 --stop-arm none \
    --arms native,prism_cli,prism_cli_shipped
# run 7: three times, Prism built from e27b5e3 (v2.15.1); --tasks guava-forwarding-delegate for the guava folders
python3 -u runners/run_arms.py --manifest <tools/run7-manifest.json> --out-dir results/run7-r1 --stop-arm none \
    --arms native,prism_cli,prism_cli_shipped
# run 8: two Prism builds that differ in the instructions prism init writes
PRISM_INIT_BIN=/path/to/current PRISM_INIT_BIN_B=/path/to/new python3 -u runners/run_arms.py \
    --manifest <tools/run8-manifest.json> --out-dir results/run8-r1 --arms prism_cli_shipped,prism_cli_shipped_b
```

Omni check: `omni-check/prep.py` (host: checkouts and SCIP artifacts), `drive.py` and `ceiling.py` (inside a
`node:24-slim` container on the Omni container's network, SpannerCG 0.1.19 from npm), `compare.py`.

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
