"""End-to-end benchmark runner: 4 arms x 3 models over validated 2026 tasks.

One cell = (task, arm, model). Each cell runs the agent in a throwaway worktree
at base_commit, captures its NON-test diff, and scores it with docker_eval
(apply test_patch + agent diff -> FAIL_TO_PASS pass & no PASS_TO_PASS regress).
The model is the only thing that varies across model rows; the arm is the only
thing that varies across arm columns (tool exposure from ab_endtoend_arms).

Backends (no ANTHROPIC_API_KEY here):
  - sonnet/haiku : `claude -p` (subscription) with the arm's --allowedTools +
    --mcp-config -- the proven ab_agentic_mcp pattern, now end-to-end.
  - local        : run_local_agent.py over ollama (no rate limit).

Resumable + auto-pause: every finished cell writes a result JSON and is skipped
on restart. On an Anthropic usage/rate-limit the cloud path writes a pause
marker (results/e2e/PAUSED.json) and the process exits 42; the caller re-invokes
after the reset (ScheduleWakeup). Run local first (free, always completes), then
cloud.
"""
from __future__ import annotations

import sys as _sys, os as _os
_H = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _d in (_H, _os.path.join(_H, "runners"), _os.path.join(_H, "aggregate"),
           _os.path.join(_H, "build"), _os.path.join(_H, "scoring")):
    if _d not in _sys.path:
        _sys.path.insert(0, _d)


import argparse
import os
import json
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOOKS_SRC = Path(__file__).resolve().parent.parent / "hooks"

import docker_eval
import fanout_eval
import wide_eval
import seeded_refactor
import java_eval
import go_eval
import js_eval
import c_eval
import run_local_agent
import usage_account
import tool_usage
from ab_endtoend_arms import ARMS, PRISM_BIN_FOR_ARM


def _prism_bin(arm: str) -> str:
    """The prism binary to invoke for `prism init`/`prism index` for this
    arm -- PATH-resolved "prism" normally, or a specific build's absolute
    path for an arm listed in PRISM_BIN_FOR_ARM (A/B'ing the engine itself
    without touching the real installed prism)."""
    return PRISM_BIN_FOR_ARM.get(arm, "prism")

OUT = Path(os.environ.get("E2E_OUT", "results/e2e"))
OUT.mkdir(parents=True, exist_ok=True)

# "ts" tasks (hono, zod, h3) share js_eval: same node:20 image, vitest runner
# chosen per repo. The tag exists so results split JS from TypeScript.
_LANG_EVAL = {"java": java_eval, "go": go_eval, "js": js_eval, "ts": js_eval, "c": c_eval}


def _is_java(task) -> bool:
    return task.get("lang") == "java"


def _repo_for(task) -> Path:
    if task.get("repo_path"):  # impact tasks name their corpus clone directly
        return Path(task["repo_path"])
    """lang-tagged tasks (java/go/js/ts/c) live in that module's REPO_DIR
    (e.g. ~/gvg-corpus/<repo>); untagged Python tasks use docker_eval's
    e2e-2026 clone convention."""
    lang = task.get("lang")
    if lang in _LANG_EVAL:
        return _LANG_EVAL[lang].REPO_DIR[task["repo"]]
    return docker_eval._repo_dir(task)


class ScorerRanNoTests(RuntimeError):
    """The test run produced no results (Docker down, image missing, build
    broken before any test started). Measured 2026-10-10: with Docker Desktop
    stopped every cell scored resolved=False with n_run=0, which reads as a
    real loss for every arm."""


def _docker_up() -> bool:
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _score(task, diff: str) -> dict:
    res = _score_inner(task, diff)
    if res.get("n_run") == 0:
        raise ScorerRanNoTests(f"scorer ran no tests for {task['instance_id']}: {res}")
    # Wide (seeded) tasks nest the test result under "tests"; zero tests there
    # is either the agent's build failing (a real loss) or Docker being down
    # (2026-10-11 ~03:10: Docker Desktop died mid-run and an echo cell scored
    # n_run=0 as a loss). Only the second is an infrastructure error.
    if (res.get("tests") or {}).get("n_run") == 0 and not _docker_up():
        raise ScorerRanNoTests(f"scorer ran no tests for {task['instance_id']} and Docker is down: {res}")
    return res


def _score_inner(task, diff: str) -> dict:
    """Kind- and language-aware scoring: fanout tasks are scored on
    green + gold-file coverage (fanout_eval); the rest on fail->pass."""
    if not diff.strip():
        return {"resolved": False, "empty_diff": True}
    if task.get("kind") == "fanout":
        return fanout_eval.score(task, diff)
    if task.get("kind") == "wide":
        return wide_eval.score(task, diff)
    if task.get("kind") == "seeded_refactor":
        return seeded_refactor.score(_repo_for(task), task, diff)
    lang = task.get("lang")
    if lang == "go":
        return go_eval.score(go_eval.REPO_DIR[task["repo"]], task, diff)
    if lang in ("js", "ts", "c"):
        mod = _LANG_EVAL[lang]
        return mod.score(mod.REPO_DIR[task["repo"]], task["repo"], task, diff)
    if _is_java(task):
        return java_eval.score(java_eval.REPO_DIR[task["repo"]], task, diff)
    return docker_eval.score(task, diff)
# A bare "429" matched paths and ids inside unrelated output (2026-10-17: a
# workspace-trust error was read as a rate limit and slept 30 minutes).
RATE_HINTS = ("rate limit", "usage limit", "http 429", "status 429", "error 429",
              "429 too many", "too many requests", "overloaded", "please try again later")


# The agent's session died because the API was unreachable, not because of
# anything the agent did. Clamshell sleep on battery (2026-09-25 22:57 ->
# 02:22) cut the network mid-run; claude -p ended with "API Error: Can't
# reach the API server (ENOTFOUND)" and the cell was scored as a loss.
NETWORK_HINTS = ("enotfound", "can't reach the api server", "econnrefused",
                 "econnreset", "etimedout", "network is down", "connection error")


def _network_down(returncode: int, blob: str) -> bool:
    """The session ended on an unreachable API. A blip claude recovered from
    internally never reaches the final output, so it doesn't count."""
    if not any(h in blob for h in NETWORK_HINTS):
        return False
    return returncode != 0 or '"is_error":true' in blob.replace(" ", "") or "api error" in blob


class RateLimited(Exception):
    pass


class TrustPrompt(RateLimited):
    """claude -p refused to apply project settings because the workspace was
    not trusted (2026-10-17, one cell of a 41-cell run, while ~/.claude.json
    was being rewritten by another session). Transient: retry in a minute."""


def _trust_prompt(returncode: int, blob: str) -> bool:
    return returncode != 0 and "has not been trusted" in blob


# The CLI's OAuth session expired mid-run (2026-09-26 21:16): sessions ended
# "Failed to authenticate: OAuth session expired and could not be refreshed"
# after 0-175k tokens and were scored as losses. Wait for a re-login instead.
AUTH_HINTS = ("failed to authenticate", "oauth session expired", "invalid api key",
              "please run /login", "authentication_error", "oauth token has expired")


def _auth_expired(returncode: int, blob: str) -> bool:
    """The session ended because the CLI lost its credentials."""
    if not any(h in blob for h in AUTH_HINTS):
        return False
    return returncode != 0 or '"is_error":true' in blob.replace(" ", "") or "failed to authenticate" in blob


class AuthExpired(RateLimited):
    """Retry the same cell after the operator re-authenticates; never score it."""


class NetworkDown(RateLimited):
    """Retry the same cell once the network is back; never score it."""


def _worktree(task):
    """Per-cell LOCAL CLONE at base_commit with every ref stripped -- NOT a
    `git worktree`. A worktree shares the corpus clone's refs, and the corpus
    was cloned after each task's fixing PR merged, so `git log --all` finds the
    gold fix. Measured 2026-09-24 over 366 cells with transcripts: 32 cells
    opened a post-base commit touching the gold source files (`git log --all
    --grep=<issue>` then `git show <sha>`), 27 of them scored resolved
    (mostly jackson-databind: pr6105, 6019, 6042, 6012, 6061, ...). Same
    leak and same fix as swebench_ab.run_arm (2026-08-15), never ported here.
    After the refs and remote are deleted, `git log --all` shows only the base
    commit's ancestry."""
    repo = _repo_for(task)
    wt = Path(tempfile.mkdtemp(prefix="e2e-run-"))
    sh = docker_eval._sh
    sh("git", "clone", "--local", "--no-checkout", "--quiet", str(repo), str(wt), timeout=600)
    # A blobless (promisor) corpus clone can't serve lazy fetches through a
    # file-path origin: point origin at the real remote for the one checkout
    # (setup time, before any agent runs), then strip it.
    if sh("git", "-C", str(repo), "config", "remote.origin.promisor",
          check=False).strip() == "true":
        upstream = sh("git", "-C", str(repo), "remote", "get-url", "origin").strip()
        sh("git", "-C", str(wt), "remote", "set-url", "origin", upstream)
        sh("git", "-C", str(wt), "config", "remote.origin.promisor", "true")
        sh("git", "-C", str(wt), "config", "remote.origin.partialclonefilter", "blob:none")
    sh("git", "-C", str(wt), "checkout", "--detach", "-f", "-q", task["base_commit"], timeout=600)
    for ref in sh("git", "-C", str(wt), "for-each-ref", "--format=%(refname)").split():
        sh("git", "-C", str(wt), "update-ref", "-d", ref)
    sh("git", "-C", str(wt), "remote", "remove", "origin", check=False)
    # No automatic maintenance in the throwaway clone. An agent's `git stash`
    # or commit started `git repack --geometric` on the 4.7 GB jackson clone:
    # 6 GB RSS per cell, and it stalled an 80-cell run (2026-10-06).
    for key, value in (("gc.auto", "0"), ("maintenance.auto", "false"), ("gc.autoDetach", "false")):
        sh("git", "-C", str(wt), "config", key, value)
    head = sh("git", "-C", str(wt), "rev-parse", "HEAD").strip()
    if head != task["base_commit"]:
        raise RuntimeError(f"checkout for {task['instance_id']} is at {head!r}, expected "
                           f"{task['base_commit']!r} -- refusing to run on the wrong code")
    return repo, wt


def _remove_worktree(wt: Path):
    shutil.rmtree(wt, ignore_errors=True)
    shutil.rmtree(_cell_m2(wt), ignore_errors=True)


# Index/tool artifacts the context tools drop into the worktree. They MUST be
# excluded from the agent diff: git apply is atomic, so a single binary stub
# (e.g. .grove/grove.db) makes the whole patch unappliable and silently zeroes
# the score (this invalidated every prism-arm cell before 2026-07-14).
TOOL_ARTIFACTS = (".grove", ".engine-b", ".prism", "prism.yaml", ".p.diff",
                  ".shale",  # mason's evidence trail
                  # prism_init writes these into the worktree (real product
                  # setup path); left unexcluded, they leaked into every
                  # prism_init scored diff and hard-failed the build on
                  # RAT-license-audited Apache projects (commons-lang: 0/11
                  # resolved, confirmed independent of code correctness --
                  # see overnight-run/INVESTIGATION.md, 2026-09-21).
                  ".claude", ".mcp.json", "CLAUDE.md",
                  # the read-guard hook's own state file (harness/hooks/
                  # prism_read_tracker.py) -- same leak class as the three
                  # above, self-inflicted this time (found 2026-09-21 in
                  # psf/requests pr7315's scored diff).
                  ".prism-read-tracker.json",
                  # Every agent-instruction file prism init can write. With
                  # zod's CLAUDE.md -> AGENTS.md symlink, init's edit lands in
                  # AGENTS.md -- a tracked file the CLAUDE.md exclusion above
                  # never covered -- so the prism arm's scored diff carried it
                  # (zod pr6129, 2026-09-26). Excluded for both arms; no task's
                  # tests read these files.
                  "AGENTS.md", "GEMINI.md", ".github/copilot-instructions.md",
                  ".cursorrules", ".windsurfrules",
                  # the spannercg arm's local graph store and repo binding
                  ".spannercg", "spannercg.json")


def _agent_diff(wt: Path, task) -> str:  # noqa: D401
    """The agent's change to NON-test files (test_patch is the harness's job)."""
    docker_eval._sh("git", "-C", str(wt), "add", "-A", check=False)
    # A wide task's rename covers tests too: its test_modules only select
    # which tests the scorer runs, they are part of the agent's work.
    excludes = [] if task.get("kind") == "wide" else [f":(exclude){m}" for m in task["test_modules"]]
    excludes += [f":(exclude){a}" for a in TOOL_ARTIFACTS]
    # pre-installed dependencies (_preinstall_node); gitignored already, this
    # holds even for a repo whose .gitignore misses a nested one
    excludes += [":(exclude,glob)**/node_modules/**"]
    # Python environments an agent builds in the worktree: click pr3244's
    # prism cell saved a 24 MB diff of 2,521 .venv-test/ files (2026-09-27).
    # A repo that tracks such a path would be unusual; none in the bed does.
    excludes += [f":(exclude,glob){g}" for g in ("**/.venv*/**", "**/venv/**", "**/site-packages/**")]
    return docker_eval._sh("git", "-C", str(wt), "diff", "--cached", "--", ".",
                           *excludes, check=False)


def _install_read_guard_hook(wt: Path, arm: str) -> None:
    """Deny a native Read that substantially overlaps a range prism already
    delivered this session. Installed with the arm's own binary
    (`prism init --read-guard`), the product path, so each arm runs the guard
    its prism ships. Until 2026-10-09 this copied harness/hooks/, a September
    copy that had drifted from prism's (no file-change check, old state
    file), so no benchmark measured the shipped guard. TOOL_ARTIFACTS already
    excludes .claude/ from the scored diff, so these files never leak into
    agent_diff."""
    r = subprocess.run([_prism_bin(arm), "init", "--read-guard", str(wt)],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or not (wt / ".claude" / "hooks" / "prism_read_guard.py").exists():
        raise RuntimeError(f"prism init --read-guard failed in {wt} (rc={r.returncode}): "
                           f"{r.stdout[-300:]} {r.stderr[-300:]}")


PRISM_INIT_ARMS = ("prism_init", "prism_init_deferred", "prism_init_no_guard", "prism_forced",
                    "prism_body_baseline", "prism_body_exp", "prism_body_exp2")


# CLI-only steering (arm prism_cli): the product block minus the MCP and
# ToolSearch routes, with the CLI commands spelled out, change-impact asked for
# as text (its default output is JSON, ~3x larger), and the same obligations.
CLI_STEERING = """
## Prism — context delivery (CLI)

Use the prism CLI, through Bash, for each repository-discovery step. Reading files
with cat/head/sed or searching with grep/rg/find/git log is not discovery — an
instruction to prefer shell tools over Read/Edit/Write does not apply to finding code.

When the task asks for a rename, a signature change, or a change to an override
or public contract: start with `prism change-impact Type.method --format text` on
the named symbol, before deciding how to make the change. Its sites are the
inventory your plan must cover: declarations, overrides and implementations, and
callers. If you don't know where the symbol is, find it first. When asked what a
proposed change would affect, use change-impact even if no edit has been decided.

Commands (run from the repository root):
  known symbol       prism lookup Type.method [more names ...]
  known file/range   prism read path/to/file --from N --to M
  unknown text       prism search term [more terms ...] --scope text --format text
                     (add --context N for surrounding lines)
  related code       prism query --terms X [Y ...]
  pre-edit sites     prism change-impact Type.method --format text

Put every symbol and term you already know into ONE call. Two lookups in a row is
one lookup you did not batch.

Obligations:
  - Relay change-impact sites as-is; a local body-only edit can proceed from the
    source you have read.
  - Report gaps; never narrow scope to fit what was found.

<!-- prism:end -->
"""


def _prism_cli_bin_dir(arm: str) -> Path:
    """A directory holding only a `prism` symlink to this arm's binary, shared
    by every cell: the agent's PATH gets it, nothing is written in the worktree."""
    target = Path(_prism_bin(arm)).resolve()
    d = Path.home() / ".cache" / "prism-bench-bin" / target.name
    d.mkdir(parents=True, exist_ok=True)
    link = d / "prism"
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to(target)
    return d


SPANNERCG_LAST: dict = {}   # what the last spannercg index reported (kept on the cell)
SPANNERCG_BIN_DIR = Path(os.environ.get(
    "SPANNERCG_BIN_DIR", str(Path.home() / ".cache/prism-bench-bin/spannercg-0.1.19/bin")))
# SpannerCG's plugin/ directory at the benchmarked commit (0be8aa4), with its MCP
# command (`npx -y @google-cloud/spannercg@0.1.19`) pointed at the pinned launcher.
SPANNERCG_PLUGIN_DIR = Path(os.environ.get(
    "SPANNERCG_PLUGIN_DIR", str(Path.home() / ".cache/prism-bench-bin/spannercg-plugin-0.1.19")))
SPANNERCG_EXTRA_TOOLS = "explore,callers,impact"   # spannercg_tools_forced


def _spannercg_setup(wt: Path, task, arm: str = "spannercg") -> None:
    """Google SpannerCG, set up the product's own way: `spannercg index` builds
    the graph into the worktree's .spannercg/ (local store; no Spanner instance
    is configured on this machine), then its Claude Code installer writes
    .mcp.json, .claude/CLAUDE.md and the UserPromptSubmit hook. The installer
    runs with a throwaway HOME so it cannot touch the operator's ~/.claude.json.
    SPANNERCG_SCIP_CMD, when set, is a shell command run in the worktree that
    must leave SCIP artifact(s) under $SCIP_OUT; they are passed to --scip."""
    scg = str(SPANNERCG_BIN_DIR / "spannercg")
    env, _ = _agent_env(wt, task)
    env["PATH"] = str(SPANNERCG_BIN_DIR) + ":" + env.get("PATH", "")
    scip_args = []
    scip_cmd = os.environ.get("SPANNERCG_SCIP_CMD")
    if scip_cmd:
        scip_out = Path(tempfile.mkdtemp(prefix="e2e-scip-"))
        r0 = subprocess.run([scip_cmd, str(wt), str(scip_out), task.get("lang") or "python"],
                            cwd=wt, env=env, capture_output=True, text=True, timeout=3600)
        arts = sorted(scip_out.glob("*.scip"))
        if r0.returncode != 0 or not arts:
            raise RuntimeError(f"SCIP build failed for {task['instance_id']} (rc={r0.returncode}): "
                               f"{(r0.stdout + r0.stderr)[-600:]}")
        dirty = docker_eval._sh("git", "-C", str(wt), "status", "--porcelain", check=False)
        if dirty.strip():
            raise RuntimeError(f"SCIP build left the tree dirty for {task['instance_id']}: {dirty[:300]}")
        for a in arts:
            scip_args += ["--scip", str(a)]
    # --scip is variadic: the path goes first or it is read as an artifact.
    r = subprocess.run([scg, "index", str(wt), *scip_args], capture_output=True, text=True,
                       timeout=3600, env=env)
    if r.returncode != 0 or not (wt / ".spannercg" / "spannercg.db").exists():
        raise RuntimeError(f"spannercg index failed for {task['instance_id']} (rc={r.returncode}): "
                           f"{(r.stdout + r.stderr)[-600:]}")
    out_lines = [l.strip() for l in (r.stdout + r.stderr).splitlines()]
    overlay = [l for l in out_lines if l.startswith("SCIP overlay:") and "edges" in l]
    if scip_args and not overlay:
        raise RuntimeError(f"spannercg index applied no SCIP overlay for {task['instance_id']}: "
                           f"{(r.stdout + r.stderr)[-600:]}")
    SPANNERCG_LAST.clear()
    SPANNERCG_LAST.update({"scip": bool(scip_args), "overlay": overlay[-1] if overlay else None,
                           "graph": next((l for l in reversed(out_lines) if "symbols" in l and "relationships" in l), None)})
    if arm == "spannercg_plugin":
        # The plugin path: no `spannercg install`, so no CLAUDE.md and no prompt
        # hook. Its skills load through --plugin-dir (_cloud_cmd). Its MCP server
        # is the plugin's own definition, handed over with --mcp-config because
        # every cell runs --strict-mcp-config (which keeps the operator's own
        # connectors out, and would drop a plugin-declared server too). Resident
        # like the other spannercg arms.
        if not (SPANNERCG_PLUGIN_DIR / ".claude-plugin" / "plugin.json").exists():
            raise RuntimeError(f"no SpannerCG plugin at {SPANNERCG_PLUGIN_DIR}")
        (wt / ".mcp.json").write_text(json.dumps({"mcpServers": {"spannercg": {
            "command": "spannercg", "args": ["serve", "--mcp"], "alwaysLoad": True}}}, indent=2))
        return
    fake_home = Path(tempfile.mkdtemp(prefix="e2e-scg-home-"))
    try:
        r2 = subprocess.run([scg, "install", "-t", "claude", "-l", "local", "--yes"], cwd=wt,
                            capture_output=True, text=True, timeout=300,
                            env={**env, "HOME": str(fake_home),
                                 "PATH": str(SPANNERCG_BIN_DIR) + ":/usr/bin:/bin"})
    finally:
        shutil.rmtree(fake_home, ignore_errors=True)
    missing = [p for p in (".mcp.json", ".claude/CLAUDE.md", ".claude/settings.json") if not (wt / p).exists()]
    if missing:
        raise RuntimeError(f"spannercg install wrote no {missing} in {wt} (rc={r2.returncode}): "
                           f"{(r2.stdout + r2.stderr)[-400:]}")
    if os.environ.get("SPANNERCG_DEFERRED") != "1":
        # Make spannercg_explore resident instead of deferred behind a
        # ToolSearch hop, the same thing the harness does for prism_init and
        # what Google's own Antigravity config does ("eager": true). As
        # installed, the 2026-12-21 probe cell never loaded the tool: the
        # agent grepped, and the hook's 15.8 KB answer was saved to a file.
        mcp_path = wt / ".mcp.json"
        cfg = json.loads(mcp_path.read_text())
        cfg["mcpServers"]["spannercg"]["alwaysLoad"] = True
        if arm == "spannercg_tools_forced":
            cfg["mcpServers"]["spannercg"].setdefault("env", {})["SPANNERCG_MCP_TOOLS"] = SPANNERCG_EXTRA_TOOLS
        mcp_path.write_text(json.dumps(cfg, indent=2))


def _spannercg_stop() -> None:
    """SpannerCG leaves a per-project helper process behind; cells run one at
    a time, so every one of this build's processes belongs to the cell that
    just ended."""
    subprocess.run(["pkill", "-f", str(SPANNERCG_BIN_DIR.parent / "node_modules/@google-cloud/spannercg/dist/bin/codegraph.js")],
                   capture_output=True)


def _index_graph(wt: Path, arm: str, task=None):
    if arm.startswith("spannercg"):
        _spannercg_setup(wt, task, arm)
        return
    if arm in ("prism_cli_shipped", "prism_cli_shipped_b"):
        # The CLI interface as shipped: `prism init --interface cli` and nothing
        # else. The steering block in CLAUDE.md is the product's; the harness
        # only checks that it is the CLI block and that no MCP server exists.
        r = subprocess.run([_prism_bin(arm), "init", "--interface", "cli", "--harness", "claude", "--yes", str(wt)],
                           capture_output=True, text=True, timeout=300)
        md = wt / "CLAUDE.md"
        text = md.read_text() if md.exists() else ""
        if ("no MCP server is registered" not in text or "You MUST use prism" not in text
                or "Prism — context delivery (CLI)" in text or (wt / ".mcp.json").exists()):
            raise RuntimeError(f"prism init --interface cli did not leave the shipped CLI setup in {wt} "
                               f"(rc={r.returncode}): {r.stdout[-300:]} {r.stderr[-300:]}")
    if arm == "prism_cli":
        # Same product setup as prism_init (init + a compiler-backed index with
        # the agent's pinned toolchains), then strip what makes it MCP.
        r = subprocess.run([_prism_bin(arm), "init", "--harness", "claude", "--yes", str(wt)],
                           capture_output=True, text=True, timeout=300)
        (wt / ".mcp.json").unlink(missing_ok=True)
        md = wt / "CLAUDE.md"
        text = md.read_text() if md.exists() else ""
        start = text.find("## Prism —")
        if start < 0:
            raise RuntimeError(f"prism init wrote no steering block in {wt} (rc={r.returncode}): {r.stderr[-300:]}")
        end = text.find("<!-- prism:end -->", start)
        end = len(text) if end < 0 else end + len("<!-- prism:end -->\n")
        md.write_text(text[:start].rstrip("\n") + "\n" + CLI_STEERING + text[end:])
    if arm in ("prism_cli", "prism_cli_shipped", "prism_cli_shipped_b"):
        env, _ = _agent_env(wt, task)
        # grafana impact tasks (Go handler questions): the frontend's TypeScript
        # deps and one Go build-tool package (pkg/build/daggerbuild/msi) leave
        # name-based gaps outside the code the questions are about (2026-12-21).
        heur = ["--allow-heuristic"] if (task or {}).get("prism_allow_heuristic") else []
        r2 = subprocess.run([_prism_bin(arm), "index", *heur, str(wt)], capture_output=True,
                            text=True, timeout=3600, env=env)
        if r2.returncode != 0:
            raise RuntimeError(f"prism index rc={r2.returncode} for {task['instance_id']} "
                               f"(compiler-backed analysis required): {r2.stderr[-600:]}")
        return
    if arm in PRISM_INIT_ARMS:
        # The real product setup path -- writes .mcp.json with the actual
        # resolved binary + --compact, and a CLAUDE.md with prism's own
        # current, correct steering (right tool name, explicit ToolSearch
        # instruction). Hand-rolled MCP configs and guidance strings rot the
        # moment prism's interface changes (measured 2026-09-20: a stale
        # ~/bin/prism path AND stale legacy tool names in ab_endtoend_arms.py,
        # both silently broken for an unknown time). `prism init` is
        # maintained by prism itself, so it can't drift out of sync this way.
        r = subprocess.run([_prism_bin(arm), "init", "--harness", "claude", "--yes", str(wt)],
                           capture_output=True, text=True, timeout=300)
        if not (wt / ".mcp.json").exists():
            raise RuntimeError(
                f"prism init did not create .mcp.json in {wt} "
                f"(rc={r.returncode}): {r.stdout[-300:]} {r.stderr[-300:]}")
        if arm in ("prism_init", "prism_init_no_guard", "prism_forced", "prism_body_baseline", "prism_body_exp", "prism_body_exp2"):
            # Make the ONE compact tool resident (alwaysLoad) instead of
            # deferred behind a ToolSearch hop. Deferred-by-default was
            # chosen on a 9-task haiku A/B (2026-08-29); on this harness's
            # own Sonnet cells 4/8 prism_source sessions never took the
            # ToolSearch hop at all -- silent, zero-cost-looking
            # non-adoption. alwaysLoad previously measured 90%+ adoption
            # (full38, 2026-08-17+) before being dropped. Under --compact
            # there is exactly one tool to make resident.
            # prism_init_deferred is the otherwise-identical control arm:
            # same real setup, same steering, alwaysLoad withheld -- isolates
            # residency's own effect instead of conflating it with "the MCP
            # server finally worked" (2026-09-22, requested by Topo).
            mcp_path = wt / ".mcp.json"
            mcp_cfg = json.loads(mcp_path.read_text())
            if "prism" in mcp_cfg.get("mcpServers", {}):
                mcp_cfg["mcpServers"]["prism"]["alwaysLoad"] = True
                mcp_path.write_text(json.dumps(mcp_cfg, indent=2))
        # init's own docs say indexing happens automatically on first use, but
        # build it explicitly up front anyway so the agent's first real call
        # never eats first-index latency or a cold-cache miss.
        # Index with the agent's own pinned toolchains (the node/go/JDK the
        # agent builds and tests with), and require the compiler-backed
        # analysis: prism index exits 3 when a language fell back to
        # name-based resolution (dependencies missing, toolchain absent).
        # A pair indexed in degraded mode measures a crippled prism, so the
        # cell stops here instead of being scored (2026-09-27: every TS cell
        # so far ran with the TypeScript analyzer killed at a 5s budget).
        env, _ = _agent_env(wt, task)
        r2 = subprocess.run([_prism_bin(arm), "index", str(wt)], capture_output=True,
                            text=True, timeout=3600, env=env)
        if r2.returncode != 0:
            raise RuntimeError(f"prism index rc={r2.returncode} for {task['instance_id']} "
                               f"(compiler-backed analysis required): {r2.stderr[-600:]}")
        if arm != "prism_init_no_guard":
            _install_read_guard_hook(wt, arm)
    elif arm.startswith("prism"):
        r = subprocess.run(["prism", "index", str(wt)], capture_output=True,
                            text=True, timeout=300)
        if r.returncode != 0:
            print(f"  [index] WARN prism index rc={r.returncode}: {r.stderr[-200:]}")
    if arm.startswith("engine-b") or arm.startswith("codegraph"):
        # engine-b requires `init` to CREATE the index; `index` only rebuilds an
        # already-initialized one and errors out on a fresh worktree ("Run
        # engine-b init first"). With capture_output that failure is silent and
        # the arm degrades to grep-only — a crippled strawman. Use init, and fail
        # loudly if the .engine-b index did not materialize so a broken cell is
        # never scored as a real engine-b result.
        r = subprocess.run(["codegraph", "init", str(wt)], capture_output=True,
                           text=True, timeout=600)
        if not (wt / ".codegraph").exists():
            raise RuntimeError(
                f"codegraph init did not create .codegraph in {wt} "
                f"(rc={r.returncode}): {r.stdout[-300:]} {r.stderr[-300:]}")


TASK_TAIL = ("\n\nFix the SOURCE code in this repository so the issue is resolved "
             "and the project's tests pass. Edit source files only; do NOT modify "
             "any test files. Before declaring the fix verified, confirm your test "
             "run actually exercises the code you just edited in THIS checkout -- "
             "not a separately installed copy (e.g. a non-editable `pip install` "
             "into a fresh venv resolves the published package, not your edit; "
             "same risk for a cached node_modules or local Maven/Go module install "
             "that shadows this repo). If you set up an isolated environment to "
             "run tests, install this repo in editable/local mode. "
             "Make the smallest change that works, then stop.")


# A seeded refactor needs its own closing instruction: the generic tail
# ("make the SMALLEST change that works, then stop") tells an agent facing a
# deliberately wide change to do the minimum — measured, the first baseline
# cell stopped after 4 turns. It also promises a test run that never happens
# here; the oracle is `mvn compile` over main sources only.
SEEDED_TAIL = ("\n\nUpdate the source so the project COMPILES again. Every "
               "implementation of the changed method and every call site must be "
               "updated — the change is deliberately wide, so do not stop at the "
               "first few. Verify with `mvn -q compile`. Edit main sources only; "
               "do not modify test files.")


# A wide task is a mandated rename: the generic tail ("smallest change",
# "do not modify tests") contradicts it, so it gets its own. Tests are
# renamed with the code; the scorer checks every site against a
# type-aware refactoring tool's result plus build and tests.
WIDE_TAIL = ("\n\nMake this change across the whole repository -- every "
             "declaration, override, implementation and call site, in source and "
             "in tests -- and nothing else. Behavior must not change: the project "
             "must build and its existing tests must pass. Before declaring it "
             "done, confirm your test run exercises THIS checkout (not a separately "
             "installed copy).")


# Host toolchains matching each scorer image (docker_eval python:3.12,
# go_eval golang:1.25, js_eval node:20, c_eval ubuntu:24.04 gcc 13; Java's
# JDK is chosen per task below, the same way java_eval picks its image).
PYTHON_HOME = Path("/opt/homebrew/opt/python@3.12/libexec")
GO_HOMES = {(1, 25): Path("/opt/homebrew/opt/go@1.25"), (1, 26): Path("/usr/local/go")}
PINNED_BIN = Path(__file__).resolve().parent.parent / "hooks/pinned-bin"  # pnpm/bun wrappers
NODE_HOME = Path("/opt/homebrew/opt/node@20")
GH_EMPTY_CONFIG = Path(tempfile.gettempdir()) / "e2e-gh-empty-config"
# Host package-manager caches for the agent, harness-owned and shared by every
# arm (the scorer's ~/.pnpm-eval-store etc. hold linux-container binaries).
AGENT_PNPM_STORE = Path.home() / ".pnpm-agent-store"
AGENT_BUN_CACHE = Path.home() / ".bun-agent-cache"
AGENT_NPM_CACHE = Path.home() / ".npm-agent-cache"
GCC = Path("/opt/homebrew/bin/gcc-13")
GXX = Path("/opt/homebrew/bin/g++-13")


AGENT_PY_VENVS = Path.home() / ".cache/prism-bench-venvs"


def _is_python(task) -> bool:
    return task.get("lang") in (None, "python") and task.get("language", "python") == "python"


def _python_venv(task) -> Path:
    """A venv with the task's base-commit project and test deps installed,
    built once per repo@base with the scorer's own install recipe (so the
    agent tests against the packages the scorer uses) and reused by every arm
    and trial. Lives outside the worktree: nothing enters the scored diff."""
    venv = AGENT_PY_VENVS / f"{task['repo'].replace('/', '__')}@{task['base_commit'][:12]}"
    # The stamp names the extra packages too: rich's venvs were built before
    # attrs joined EXTRA_PIP and were never rebuilt, so test_pretty.py could
    # not import and agents spent calls working around it (2026-10-11).
    stamp = task["base_commit"] + " " + " ".join(docker_eval.EXTRA_PIP.get(task["repo"], []))
    if (venv / ".ready").exists() and (venv / ".ready").read_text() == stamp:
        return venv
    import shutil as _shutil
    _shutil.rmtree(venv, ignore_errors=True)
    AGENT_PY_VENVS.mkdir(parents=True, exist_ok=True)
    src = Path(tempfile.mkdtemp(prefix="venvsrc-"))
    try:
        docker_eval._sh("git", "clone", "--local", "--no-checkout", "--quiet", str(_repo_for(task)), str(src), timeout=600)
        docker_eval._sh("git", "-C", str(src), "checkout", "--quiet", task["base_commit"], timeout=300)
        subprocess.run([str(PYTHON_HOME / "bin/python3"), "-m", "venv", str(venv)], check=True)
        extra = " ".join(docker_eval.EXTRA_PIP.get(task["repo"], []))
        pip = str(venv / "bin/pip")
        recipe = ("export SETUPTOOLS_SCM_PRETEND_VERSION=0.0.0 PDM_BUILD_SCM_VERSION=0.0.0 "
                  "HATCH_VCS_PRETEND_VERSION=0.0.0 UV_DYNAMIC_VERSIONING_BYPASS=0.0.0; "
                  f"{pip} install -q --upgrade pip >/dev/null 2>&1; "
                  f"({pip} install -q '.[dev]' 2>/dev/null || {pip} install -q '.[test]' 2>/dev/null "
                  f"|| {pip} install -q '.[tests]' 2>/dev/null || {pip} install -q .); "
                  f"{pip} install -q --group dev >/dev/null 2>&1; {pip} install -q --group tests >/dev/null 2>&1; "
                  "for f in requirements/dev.txt requirements-dev.txt requirements/tests.txt "
                  "requirements/test.txt dev-requirements.txt; do "
                  f"[ -f \"$f\" ] && {pip} install -q -r \"$f\" >/dev/null 2>&1; done; "
                  f"{pip} install -q pytest pytest-timeout {extra}")
        r = subprocess.run(["bash", "-lc", recipe], cwd=src, capture_output=True, text=True, timeout=1800)
        if r.returncode != 0:
            raise RuntimeError(f"agent venv build failed for {task['instance_id']}: {r.stderr[-600:]}")
        (venv / ".ready").write_text(stamp)
    finally:
        _shutil.rmtree(src, ignore_errors=True)
    return venv


def _place_generated_version_files(venv: Path, wt: Path) -> None:
    """Build backends like hatch-vcs generate pkg/_version.py at install time;
    a source checkout lacks it, so importing from the worktree fails (urllib3).
    Copy the installed copy in, only where git ignores that path, so the
    scored diff can never contain it."""
    for gen in venv.glob("lib/python*/site-packages/*/_version.py"):
        pkg = gen.parent.name
        for dest in (wt / "src" / pkg / "_version.py", wt / pkg / "_version.py"):
            if dest.parent.is_dir() and not dest.exists():
                ignored = subprocess.run(["git", "-C", str(wt), "check-ignore", "-q", str(dest)]).returncode == 0
                if ignored:
                    shutil.copyfile(gen, dest)


MINIMAL_TAIL = "\n\nResolve this issue in this repository."
FORCED_TAIL = ("\n\nResolve this issue in this repository. Required steps: before editing a function or method, call the prism "
               "tool with op change_impact on it, for example {\"op\":\"change_impact\",\"args\":{\"name\":\"Type.method\"}}, and read "
               "the answer. After your last edit and before running any build or tests, call the prism tool with "
               "{\"op\":\"verify\",\"args\":{}} and act on what it reports.")


def _agent_env(wt: Path, task) -> tuple[dict, dict]:
    """The agent's environment, identical for every arm of a task.

    Runtimes are pinned to what the scorer uses instead of whatever the host
    defaults to. Unpinned, the host's Java 27 broke Mockito, and each agent
    found its own way out -- native switched to JDK 17, prism excluded
    failing tests and stayed on 27 -- so paired arms ran on different
    runtimes (jackson pr6099, 2026-09-25). Fails loudly when the pinned
    runtime is missing rather than silently falling back to the host's.
    """
    env = dict(os.environ)
    # Apache RAT fails the agent's own mvn builds on any header-less file, and
    # prism_init arms carry .mcp.json + CLAUDE.md in the worktree (native arms
    # carry nothing) -- every commons-lang prism cell burned turns on
    # -Drat.skip / JAVA_HOME workarounds (2026-09-25 rerun audit). Skip RAT in
    # every arm via the environment so neither worktree gains a file. Scoring
    # is unaffected: tool artifacts are already excluded from the scored diff.
    env["MAVEN_ARGS"] = (env.get("MAVEN_ARGS", "") + " -Drat.skip=true").strip()
    jdk = 17
    if _is_java(task):
        # -nsu: resolve a still-unreleased SNAPSHOT parent (jackson-base
        # 3.3.0-SNAPSHOT) from the cached snapshot the scorer uses.
        env["MAVEN_ARGS"] += " -nsu"
        # Repository settings go through MAVEN_OPTS (JVM system properties):
        # every launcher honours it, including dubbo's jar-based mvnw 3.1.1,
        # which ignores MAVEN_ARGS.
        head = _cell_m2(wt)
        head.mkdir(parents=True, exist_ok=True)
        AGENT_M2_SEED.mkdir(parents=True, exist_ok=True)
        env["MAVEN_OPTS"] = (env.get("MAVEN_OPTS", "") +
                             f" -Dmaven.repo.local={head}"
                             f" -Dmaven.repo.local.tail={AGENT_M2_SEED},{SCORER_M2_REPO}").strip()
        # same era rule the scorer uses to pick its maven image
        jdk = int(java_eval.image_for(
            java_eval.commit_date(wt, task["base_commit"])).rsplit("-", 1)[1])
    java_home = Path(f"/opt/homebrew/opt/openjdk@{jdk}")
    # Go follows the base's go.mod, the same rule go_eval picks its image by
    # (gin pr4805/pr4819 need 1.26; the agent had 1.25 and couldn't build).
    go_ver = tuple(task["go_version"]) if task.get("go_version") else (1, 25)
    if task.get("lang") == "go" and task.get("repo") in go_eval.REPO_DIR:
        go_ver = go_eval.go_version_for(go_eval.REPO_DIR[task["repo"]], task["base_commit"])
    go_home = GO_HOMES[go_ver]
    for need in (java_home / "bin/java", PYTHON_HOME / "bin/python3",
                 go_home / "bin/go", NODE_HOME / "bin/node", GCC, GXX,
                 PINNED_BIN / "pnpm", PINNED_BIN / "bun"):
        if not need.exists():
            raise RuntimeError(f"pinned runtime missing on host: {need}")
    env["JAVA_HOME"] = str(java_home)
    py_venv = _python_venv(task) if _is_python(task) else None
    # pnpm/bun wrappers run the exact versions js_eval installs with, through
    # the pinned node's npx (hono uses bun.lock, zod/h3 pnpm 10).
    bins = ":".join(map(str, [java_home / "bin", PYTHON_HOME / "bin",
                              go_home / "bin", NODE_HOME / "bin", PINNED_BIN]))
    if py_venv:
        # A developer has the project and its test tools installed. Without
        # this, every Python cell spent 2-3 calls discovering that the package
        # is not importable and pytest is missing (2026-09-29 audit: native
        # 2.2, prism 3.5 friction calls per Python task; Go/Java/TS ~0). The
        # venv holds the base commit's deps; PYTHONPATH puts the worktree's
        # own code ahead of the installed copy so edits take effect.
        bins = str(py_venv / "bin") + ":" + bins
        env["VIRTUAL_ENV"] = str(py_venv)
        src = wt / "src"
        env["PYTHONPATH"] = ":".join(str(x) for x in ([src] if src.is_dir() else []) + [wt])
        _place_generated_version_files(py_venv, wt)
    env["PATH"] = bins + ":" + env.get("PATH", "")
    # Claude Code's Bash tool runs off a snapshot of a login shell, which
    # re-sorts PATH and puts /opt/homebrew/bin back in front. This ZDOTDIR
    # sources the user's real zsh files, then re-prepends E2E_PINNED_PATH.
    env["ZDOTDIR"] = str(Path(__file__).resolve().parent.parent / "hooks/pinned-zdotdir")
    env["E2E_PINNED_PATH"] = bins
    env["SHELL_SESSIONS_DISABLE"] = "1"  # macOS zsh would write .zsh_sessions/ into ZDOTDIR
    # golang:1.25 runs with GOTOOLCHAIN=local; without it the host go
    # silently downloads whatever toolchain a go.mod asks for.
    env["GOTOOLCHAIN"] = "local"
    env["CC"], env["CXX"] = str(GCC), str(GXX)
    # gh unauthenticated for every arm (a sweep50 cell ran `gh pr diff` on its
    # own task's PR, 2026-09-26). The upstream_guard hook is the real block;
    # this removes the credentials in case a command slips past it.
    for k in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"):
        env.pop(k, None)
    GH_EMPTY_CONFIG.mkdir(parents=True, exist_ok=True)
    env["GH_CONFIG_DIR"] = str(GH_EMPTY_CONFIG)
    # JS/TS: the same stores the harness pre-installs node_modules from
    # (_preinstall_node), so an agent's own `pnpm install` finds them warm
    # instead of relinking against another store; pnpm must not fetch the
    # packageManager-pinned version (zod pins pnpm@10.12.1) -- the scorer
    # installs with manage-package-manager-versions=false too.
    env["npm_config_store_dir"] = str(AGENT_PNPM_STORE)
    env["npm_config_manage_package_manager_versions"] = "false"
    env["npm_config_cache"] = str(AGENT_NPM_CACHE)
    # cached registry metadata is good enough; npm/npx/pnpm stop asking the
    # registry on every call (express has no lockfile: `npm install` works
    # offline from the warm cache only with this)
    env["npm_config_prefer_offline"] = "true"
    env["BUN_INSTALL_CACHE_DIR"] = str(AGENT_BUN_CACHE)
    return env, {"java": jdk, "python": "3.12", "go": f"{go_ver[0]}.{go_ver[1]}", "node": "20",
                 "pnpm": "10.33.2", "bun": "1.2.20", "cc": "gcc-13"}


# Maven for the agent: a fresh per-cell local repository (so one cell's
# `mvn install` never reaches another cell or arm) chained onto two read-only
# tails -- the scorer's own cache and a harness-owned seed holding whatever
# the host build needs beyond it (build/warm_agent_m2.py fills it).
SCORER_M2_REPO = java_eval.M2 / "repository"
AGENT_M2_SEED = Path.home() / ".m2-agent-seed"


def _cell_m2(wt: Path) -> Path:
    # A task working in a subdirectory (guava/) keeps the repo outside the checkout.
    if (wt.parent / ".git").exists():
        wt = wt.parent
    return Path(str(wt) + "-m2")


def _pin_java_worktree(wt: Path, task) -> bool:
    """Give the agent the scorer's build: pin the SNAPSHOT parent POM to its
    release exactly as java_eval does before scoring, committed on top of
    base so the agent's diff (and `git status`) never shows it.

    Historical jackson bases name a garbage-collected SNAPSHOT parent; the
    agent's mvn couldn't resolve it and burned 20-30 turns on it (pr5994
    hand-built and install-file'd a fake parent; pr5943/pr5959 hand-edited
    POM copies) while the scorer quietly pinned (2026-09-26 review)."""
    if not _is_java(task) or not java_eval._pin_snapshot_parent(wt):
        return False
    sh = docker_eval._sh
    sh("git", "-C", str(wt), "-c", "user.name=e2e-harness", "-c", "user.email=e2e-harness@localhost",
       "-c", "commit.gpgsign=false", "commit", "-q", "-m",
       "build: pin SNAPSHOT parent POM to its release (harness setup, not part of the task)",
       "--", "pom.xml")
    return True


NODE_TOOLS = Path.home() / ".e2e-node-tools"   # hooks/pinned-bin wrappers exec these
NODE_TOOL_VERSIONS = {"pnpm": "10.33.2", "bun": "1.2.20"}


def _ensure_node_tools(env: dict) -> None:
    """Install the pinned pnpm/bun once, with the pinned node's npm. The
    wrappers otherwise run `npx -y pnpm@X`, which asks the registry on every
    call: slow, and it fails offline even with the package cached."""
    for tool, ver in NODE_TOOL_VERSIONS.items():
        prefix = NODE_TOOLS / f"{tool}-{ver}"
        if (prefix / "bin" / tool).exists():
            continue
        subprocess.run(["npm", "install", "-g", "--no-audit", "--no-fund", "--prefix",
                        str(prefix), f"{tool}@{ver}"], env=env, check=True,
                       capture_output=True, text=True, timeout=600)


def _node_install_cmd(repo: str) -> str:
    """The scorer's install command (js_eval.INSTALL_CMD), run on the host
    with the pinned wrappers and against the agent's store instead of the
    container's."""
    cmd = js_eval.INSTALL_CMD[repo].replace("--store-dir /pnpm-store",
                                            f"--store-dir {AGENT_PNPM_STORE}")
    for tool, ver in NODE_TOOL_VERSIONS.items():
        cmd = cmd.replace(f"npx -y {tool}@{ver} ", f"{tool} ")
    return cmd


def _preinstall_node(wt: Path, task) -> dict:
    """Install a JS/TS task's node_modules before the agent starts, for every
    arm alike, with the scorer's own install command and the pinned node 20.

    Without it each agent set up node on its own: zod pr6439 tried
    `nvm use 24`, hono pr5164 went through yarn/npx/bun/bunx (6 turns vs the
    other arm's 2) -- build churn that landed on either arm at random
    (2026-09-26 heavy-cell review). node_modules is gitignored in all four
    repos and excluded from the scored diff; the tree must be clean after."""
    if task.get("lang") not in ("js", "ts") or task.get("repo") not in js_eval.INSTALL_CMD:
        return {}
    env, _ = _agent_env(wt, task)
    _ensure_node_tools(env)
    before = docker_eval._sh("git", "-C", str(wt), "status", "--porcelain", check=False)
    t0 = time.monotonic()
    r = subprocess.run(["bash", "-c", _node_install_cmd(task["repo"])], cwd=wt, env=env,
                       capture_output=True, text=True, timeout=1500)
    if r.returncode != 0:
        raise RuntimeError(f"node pre-install failed for {task['instance_id']} "
                           f"(rc={r.returncode}): {(r.stdout + r.stderr)[-400:]}")
    after = docker_eval._sh("git", "-C", str(wt), "status", "--porcelain", check=False)
    dirty = "\n".join(sorted(set(after.splitlines()) - set(before.splitlines())))
    if dirty:
        raise RuntimeError(f"node pre-install left the tree dirty for "
                           f"{task['instance_id']}: {dirty[:300]}")
    return {"node_preinstall_s": round(time.monotonic() - t0, 1)}


def _upstream_guard_settings(arm: str = "") -> str:
    """--settings JSON passed to EVERY arm's claude -p: a PreToolUse hook that
    denies fetching from the upstream code host (hooks/upstream_guard.py).
    Passed on the command line, not written into the worktree, so native arms
    stay free of .claude/ files and both arms carry the identical hook; it
    merges with the prism arms' worktree read-guard hooks."""
    cmd = f"python3 {HOOKS_SRC / 'upstream_guard.py'}"
    hooks = [{"matcher": "Bash|WebFetch", "hooks": [{"type": "command", "command": cmd}]}]
    if arm in ("spannercg_forced", "spannercg_tools_forced"):
        # Test-only arms (2026-12-21): grep/rg/find and Grep/Glob are denied with
        # a pointer to spannercg_explore (hooks/forced_spannercg_guard.py); the
        # tools variant's pointer also names spannercg_callers and spannercg_impact.
        variant = " tools" if arm == "spannercg_tools_forced" else ""
        hooks.append({"matcher": "Bash|Grep|Glob", "hooks": [{"type": "command",
                      "command": f"python3 {HOOKS_SRC / 'forced_spannercg_guard.py'}{variant}"}]})
    if arm == "prism_forced":
        # Test-only arm (2026-10-11): grep/rg/find and Grep/Glob are denied with
        # a pointer to prism search (hooks/forced_prism_guard.py).
        hooks.append({"matcher": "Bash|Grep|Glob", "hooks": [{"type": "command",
                      "command": f"python3 {HOOKS_SRC / 'forced_prism_guard.py'}"}]})
    return json.dumps({"hooks": {"PreToolUse": hooks}})


def _cloud_cmd(model: str, arm: str, wt: Path, prompt: str) -> list:
    spec = ARMS[arm]
    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "json",
           # Headless sessions store thinking blocks with empty text unless
           # the display is set explicitly (CLI 2.1.296); summarized keeps
           # the agent's reasoning readable in the preserved transcript.
           "--thinking-display", "summarized",
           "--dangerously-skip-permissions", "--strict-mcp-config",
           "--settings", _upstream_guard_settings(arm),
           "--allowedTools", *spec["allowed"]]
    if arm in PRISM_INIT_ARMS or arm.startswith("spannercg"):
        cmd += ["--mcp-config", str(wt / ".mcp.json")]
    elif spec["mcp"]:
        cmd += ["--mcp-config", spec["mcp"]]
    if arm == "spannercg_plugin":
        cmd += ["--plugin-dir", str(SPANNERCG_PLUGIN_DIR)]
    return cmd


WARM_TTL_S = 50 * 60  # the CLI's prompt cache lives 1 hour


def warm_cache(task: dict, arm: str, model: str) -> None:
    """Write the arm's shared prompt prefix (system prompt, tool definitions,
    MCP schemas) to the prompt cache before its first real cell. Measured
    2026-10-06: the first cell of a cold run wrote 13.7k extra cache tokens
    (~$0.05) that every later cell read, which made that one cell, and its arm,
    look more expensive. Same command and setup as a real cell, trivial prompt.
    Skipped when this arm and model were warmed within WARM_TTL_S."""
    if model == "local" or arm in ("mason", "mason_walk"):
        return
    stamp = OUT / f".warm.{model}.{arm}"
    if stamp.exists() and time.time() - stamp.stat().st_mtime < WARM_TTL_S:
        return
    repo, wt = _worktree(task)
    try:
        _prepare_build_env(wt, task)
        _index_graph(wt, arm, task)
        env, _ = _agent_env(wt, task)
        cmd = _cloud_cmd(model, arm, wt, "Reply with the single word OK. Do not use any tools.")
        r = subprocess.run(cmd, cwd=wt, capture_output=True, text=True, timeout=600, env=env)
        cost = None
        try:
            cost = json.loads(r.stdout).get("total_cost_usd")
        except Exception:
            pass
        print(f"  (warmed {model} {arm}: rc={r.returncode} cost={cost})", flush=True)
    finally:
        _remove_worktree(wt)
    stamp.touch()


def _run_cloud(model: str, arm: str, wt: Path, task) -> dict:
    spec = ARMS[arm]
    tail = {"seeded_refactor": SEEDED_TAIL, "wide": WIDE_TAIL}.get(task.get("kind"), TASK_TAIL)
    if os.environ.get("E2E_TAIL") == "forced":
        # Probe (2026-09-29): require the graph ops, to see whether the agent
        # can make the calls and whether their answers change its work.
        tail = FORCED_TAIL
    if os.environ.get("E2E_TAIL") == "minimal":
        # What a user types: the issue and "resolve it". The default tails
        # coach every arm ("smallest change, then stop", "confirm your test
        # run exercises THIS checkout"), which can shrink the differences a
        # context tool makes (2026-09-29).
        tail = MINIMAL_TAIL
    prompt = spec["guidance"] + "\n\nISSUE:\n" + task["problem_statement"] + tail
    if task.get("kind") == "impact":
        # The change-impact suite's own prompt (product_impact_suite.prompt_for),
        # unchanged, after the arm's guidance.
        prompt = (spec["guidance"] + ("\n\n" if spec["guidance"] else "") + IMPACT_PREAMBLE
                  + task["problem_statement"])
    cmd = _cloud_cmd(model, arm, wt, prompt)
    env, runtimes = _agent_env(wt, task)
    if arm in ("prism_cli", "prism_cli_shipped", "prism_cli_shipped_b") or arm.startswith("spannercg"):
        cli_dir = str(_prism_cli_bin_dir(arm)) if arm.startswith("prism_cli") else str(SPANNERCG_BIN_DIR)
        env["PATH"] = cli_dir + ":" + env.get("PATH", "")
        if env.get("E2E_PINNED_PATH"):
            env["E2E_PINNED_PATH"] = cli_dir + ":" + env["E2E_PINNED_PATH"]
    t0 = time.monotonic()
    try:
        r = subprocess.run(cmd, cwd=wt, capture_output=True, text=True, timeout=1800, env=env)
    finally:
        if arm.startswith("spannercg"):
            _spannercg_stop()
    blob = (r.stdout + r.stderr).lower()
    if _trust_prompt(r.returncode, blob):
        raise TrustPrompt(blob[-300:])
    if r.returncode != 0 and any(h in blob for h in RATE_HINTS):
        raise RateLimited(blob[-300:])
    if _auth_expired(r.returncode, blob):
        raise AuthExpired(blob[-300:])
    if _network_down(r.returncode, blob):
        raise NetworkDown(blob[-300:])
    rec = {"wall_s": round(time.monotonic() - t0, 1), "runtimes": runtimes}
    try:
        j = json.loads(r.stdout)
        # `turns` is the CLI's num_turns: TOOL CALLS plus the final answer,
        # so parallel calls in one response count separately. Cost follows
        # api_calls (model responses; each re-reads the cached context).
        # Measured 2026-10-05: one cell = 9 num_turns but 5 API calls.
        rec.update(turns=j.get("num_turns"), cost_usd=j.get("total_cost_usd"))
        rec["final_text"] = j.get("result")
        rec["usage"] = usage_account.cli_usage(j)
        # The model that actually ran: --model aliases ("sonnet") move to new
        # releases without notice (2026-09-28 the alias switched from
        # claude-sonnet-5 to claude-sonnet-5-5 between two cells of one pair).
        mu = j.get("modelUsage") or {}
        rec["models_used"] = sorted(mu)
        if mu:
            rec["model"] = max(mu, key=lambda m: (mu[m] or {}).get("outputTokens", 0))
        rec["session_id"] = rec["usage"].get("session_id")
        rec["api_calls"] = _api_calls(rec["session_id"])
        # Per-request usage with the cache-write TTL split, persisted now:
        # Claude Code deletes the transcript after 30 days, and the cost
        # question (2026-10-17) is which request paid for which cache write.
        tu = usage_account.transcript_usage(rec["session_id"])
        rec["usage"]["transcript"] = {k: tu[k] for k in (
            "transcript", "messages", "requests", "tokens", "cache_ttl", "per_request",
            "cache_hit_rate", "warnings", "_unavailable") if k in tu}
        rec["startup"] = usage_account.startup_split(tu.get("per_request") or [], rec.get("model"),
                                                     rec.get("cost_usd"), cold=os.environ.get("E2E_COLD") == "1")
        # Which tools the agent used, prism by op (scoring/tool_usage.py), so
        # adoption is on every cell instead of reconstructed from transcripts
        # that Claude Code deletes after 30 days.
        rec["tool_usage"] = tool_usage.usage(rec["session_id"])
        rec["tokens_request"] = rec["usage"]["input_total"]
        u = rec["usage"]["tokens"]
        rec["tokens_out"] = u["output"]
        rec["tokens_cache_read"] = u["cache_read"]
        rec["tokens_cache_write"] = u["cache_creation"]
    except Exception:
        if any(h in blob for h in RATE_HINTS):
            raise RateLimited(blob[-300:])
        rec["agent_error"] = (r.stderr or r.stdout)[-200:]
    rec["tool_trace"] = _tool_trace_for(wt)
    return rec


def _preserve_transcript(session_id, dest: Path) -> str | None:
    """Copy the CLI's session transcript (and its subagent transcripts) into
    the results dir: Claude Code deletes ~/.claude/projects transcripts after
    30 days, and the agents' reasoning is part of the evidence."""
    if not session_id:
        return None
    for f in Path.home().glob(f".claude/projects/*/{session_id}.jsonl"):
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)
        side = f.with_suffix("")  # <session>/ holds subagent transcripts
        if side.is_dir():
            shutil.copytree(side, dest.with_suffix(""), dirs_exist_ok=True)
        return str(dest)
    return None


def _api_calls(session_id) -> int | None:
    """Model responses in the session: distinct assistant message ids in the
    CLI transcript (one response may hold several tool calls, which num_turns
    counts separately). None when the transcript is not found; the CLI
    flushes it asynchronously, so retry briefly."""
    if not session_id:
        return None
    for _ in range(10):
        for f in Path.home().glob(f".claude/projects/*/{session_id}.jsonl"):
            ids = set()
            for line in f.open():
                try:
                    m = json.loads(line).get("message") or {}
                except Exception:
                    continue
                if m.get("role") == "assistant" and m.get("id"):
                    ids.add(m["id"])
            if ids:
                return len(ids)
        time.sleep(1)
    return None


def _tool_trace_for(wt: Path) -> dict:
    """Tool-call counts for the session that just ran in worktree wt, mined
    from the claude CLI's own transcript (~/.claude/projects/<cwd-slug>/).
    The -p JSON output carries no per-tool trace; without this the routing
    question ('did the agent grep or graph?') needs manual excavation —
    measured, it was the most useful column of the 2026-08-06 analysis.
    Best-effort: {} when the transcript is not found."""
    # macOS: mkdtemp returns /var/... but the claude CLI records the RESOLVED
    # cwd (/private/var/...) — try both slugs (measured: the unresolved slug
    # matched nothing and every cell's trace came back empty).
    # Match by the worktree's BASENAME, not a computed slug: the CLI rewrites
    # more than slashes (temp names containing "_" come back hyphenated), so
    # any slug we compute here can silently miss. Globbing the basename is
    # robust to whatever transformation it applies to the prefix.
    base = Path(wt).name.replace("_", "-")
    hits = sorted(Path.home().glob(f".claude/projects/*{base}"),
                  key=lambda d: d.stat().st_mtime, reverse=True)
    if hits:
        pdir = hits[0]
        counts: dict = {}
        scope_text = 0
        for f in pdir.glob("*.jsonl"):
            for line in f.open():
                try:
                    j = json.loads(line)
                except Exception:
                    continue
                if j.get("type") != "assistant":
                    continue
                for c in ((j.get("message") or {}).get("content") or []):
                    if isinstance(c, dict) and c.get("type") == "tool_use":
                        counts[c["name"]] = counts.get(c["name"], 0) + 1
                        if c["name"].endswith("prism_search") and \
                                (c.get("input") or {}).get("scope") == "text":
                            scope_text += 1
        if scope_text:
            counts["_prism_search_scope_text"] = scope_text
        if counts:
            return counts
    candidates = [str(wt), str(Path(wt).resolve()), "/private" + str(wt)]
    # The CLI flushes its session transcript asynchronously, so a read the
    # instant the process exits can find nothing (measured: 2 cells came back
    # with an empty trace and were briefly misread as "the agent made no
    # searches"). Retry briefly before giving up.
    pdir = None
    for _ in range(10):
        for c in candidates:
            d = Path.home() / ".claude" / "projects" / c.replace("/", "-")
            if d.exists() and any(d.glob("*.jsonl")):
                pdir = d
                break
        if pdir:
            break
        time.sleep(1)
    if pdir is None:
        return {"_trace_unavailable": 1}
    counts: dict = {}
    scope_text = 0
    for f in pdir.glob("*.jsonl"):
        for line in f.open():
            try:
                j = json.loads(line)
            except Exception:
                continue
            if j.get("type") != "assistant":
                continue
            for c in ((j.get("message") or {}).get("content") or []):
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    counts[c["name"]] = counts.get(c["name"], 0) + 1
                    if c["name"].endswith("prism_search") and \
                            (c.get("input") or {}).get("scope") == "text":
                        scope_text += 1
    if scope_text:
        counts["_prism_search_scope_text"] = scope_text
    return counts


def _run_mason(wt: Path, task, arm: str = "mason") -> dict:
    """The competent-local-harness arm: mason (Prism baked in, self-indexes).
    Output is teed to a visible per-cell log; capped at 30 min — the SAME
    budget the cloud arms get (subprocess timeout 1800). The old 600s cap
    killed 11/15 mason v0.28 cells mid-flight: the completeness gate and
    prepare obligations do strictly more engine work per task, and a slow
    local model pays for it in wall-clock, not correctness.

    Two arms share this driver so the ONLY variable is context delivery:
      - "mason":       default (code_context whole-neighborhood dump)
      - "mason_walk":  MASON_WALK=1 (graph_focus part-by-part walk)
    MASON_BIN selects the binary (default "mason") so an experimental build can
    be A/B'd against the released one."""
    import os as _os
    prompt = task["problem_statement"] + TASK_TAIL
    log = OUT / f"{task['instance_id']}.{arm}.transcript.txt"
    binary = _os.environ.get("MASON_BIN", "mason")
    env = dict(_os.environ)
    if arm == "mason_walk":
        env["MASON_WALK"] = "1"
    else:
        env.pop("MASON_WALK", None)
    t0 = time.monotonic()
    timed_out = False
    with open(log, "w") as fh:
        p = subprocess.Popen([binary, "--yes", "--model", "ollama:qwen3-coder:30b",
                              prompt], cwd=wt, stdout=fh, stderr=subprocess.STDOUT,
                             text=True, env=env)
        try:
            p.wait(timeout=1800)
        except subprocess.TimeoutExpired:
            p.kill(); p.wait(); timed_out = True
    return {"wall_s": round(time.monotonic() - t0, 1), "timed_out": timed_out,
            "transcript": str(log)}


def _save_diff(task, model: str, arm: str, tag: str, diff: str):
    """Persist the agent diff next to the cell JSON so failed fixes can be
    inspected after the worktree is gone."""
    (OUT / f"{task['instance_id']}.{model}.{arm}{tag}.diff").write_text(diff)


def _prepare_build_env(wt: Path, task) -> dict:
    """Identical for every arm: the Java parent pin and the JS/TS
    node_modules pre-install, both before any tool indexes the tree."""
    setup = {}
    if _pin_java_worktree(wt, task):
        setup["java_parent_pinned"] = True
    setup.update(_preinstall_node(wt, task))
    setup.update(_predownload_go_modules(wt, task))
    setup.update(_prebuild_go(wt, task))
    return setup


def _prebuild_go(wt: Path, task) -> dict:
    """Compile a Go task's packages and tests into the shared build cache
    before every arm. prism index type-checks the tree (warming GOCACHE)
    before the prism arm's agent starts, so without this the native agent
    met a cold cache whenever it ran first and the prism agent never did:
    the arm order changed build times inside the agent's session."""
    if task.get("lang") != "go" or not (wt / "go.mod").exists():
        return {}
    env, _ = _agent_env(wt, task)
    t0 = time.monotonic()
    subprocess.run(["go", "test", "-count=1", "-run", "^$", "./..."], cwd=wt, env=env,
                   capture_output=True, text=True, timeout=1500)
    dirty = docker_eval._sh("git", "-C", str(wt), "status", "--porcelain", check=False)
    if dirty.strip():
        raise RuntimeError(f"go prebuild left the tree dirty for {task['instance_id']}: {dirty[:300]}")
    return {"go_prebuild_s": round(time.monotonic() - t0, 1)}


def _venv_fingerprint(venv: Path | None) -> str | None:
    """Every file under the venv with its size and mtime: an agent's
    pip install changes it."""
    if venv is None or not venv.exists():
        return None
    import hashlib
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(venv)):
        for name in sorted(files):
            if name.endswith(".pyc"):
                continue
            f = Path(root) / name
            try:
                st = f.stat()
            except OSError:
                continue
            h.update(f"{f.relative_to(venv)}\0{st.st_size}\0{int(st.st_mtime)}\n".encode())
    return h.hexdigest()


def _predownload_go_modules(wt: Path, task) -> dict:
    """Download a Go task's module dependencies before anything indexes the
    tree, for every arm alike, with the agent's pinned Go. A developer's
    checkout has them; without them Go type-checking of every package that
    imports a missing module is partial (gin: binding and render import
    go.mongodb.org/mongo-driver)."""
    if task.get("lang") != "go" or not (wt / "go.mod").exists():
        return {}
    env, _ = _agent_env(wt, task)
    t0 = time.monotonic()
    r = subprocess.run(["go", "mod", "download"], cwd=wt, env=env,
                       capture_output=True, text=True, timeout=1500)
    if r.returncode != 0:
        raise RuntimeError(f"go mod download failed for {task['instance_id']}: {(r.stdout + r.stderr)[-400:]}")
    dirty = docker_eval._sh("git", "-C", str(wt), "status", "--porcelain", check=False)
    if dirty.strip():
        raise RuntimeError(f"go mod download left the tree dirty for {task['instance_id']}: {dirty[:300]}")
    return {"go_mod_download_s": round(time.monotonic() - t0, 1)}


IMPACT_PREAMBLE = """Analyze only the repository in your current working directory. Do not edit source files.
Do not use the network, other repository copies, benchmark files, git history, saved answers,
memory, skills, or delegated agents. Use local repository evidence to solve this task.
Return ONLY one JSON object with keys sites (array of strings), complete (boolean),
and unresolved (array of strings). Each site must be <repo-relative-path>:<FunctionOrMethodName>.
Enumerate production-source methods/functions containing every affected call, declaration, and
override. Deduplicate the same path and method. Do not include tests, types, fields, or the same
edit location twice. Claim complete only if justified.

ISSUE:
"""


def _npm_ci_impact(wd: Path, task) -> dict:
    """A JS/TS impact task's dependencies, for every arm alike (both tools'
    TypeScript analysis needs the project's compiler and extended tsconfigs)."""
    if task.get("lang") not in ("ts", "js") or not (wd / "package-lock.json").exists():
        return {}
    env, _ = _agent_env(wd, task)
    t0 = time.monotonic()
    r = subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=wd, env=env,
                       capture_output=True, text=True, timeout=1500)
    if r.returncode != 0:
        raise RuntimeError(f"npm ci failed for {task['instance_id']}: {(r.stdout + r.stderr)[-400:]}")
    dirty = docker_eval._sh("git", "-C", str(wd), "status", "--porcelain", check=False)
    if dirty.strip():
        raise RuntimeError(f"npm ci left the tree dirty for {task['instance_id']}: {dirty[:300]}")
    return {"npm_ci_s": round(time.monotonic() - t0, 1)}


def run_impact_cell(task: dict, arm: str, model: str) -> dict:
    """A change-impact question (tasks/manual): no edit, the answer is a site
    list scored against the task's compiler-derived oracle (scoring/score.py
    via lib.scoring). The agent works in task["subdir"] of the checkout when
    the task names one (guava's sources live in guava/)."""
    from lib import scoring as _scoring
    from schema import Answer, Task
    repo, wt = _worktree(task)
    wd = wt / task["subdir"] if task.get("subdir") else wt
    try:
        setup = {}
        if _pin_java_worktree(wt, task):
            setup["java_parent_pinned"] = True
        setup.update(_predownload_go_modules(wd, task))
        setup.update(_npm_ci_impact(wd, task))
        _index_graph(wd, arm, task)
        meta = _run_cloud(model, arm, wd, task)
        diff = _agent_diff(wt, task)
    finally:
        _remove_worktree(wt)
        shutil.rmtree(_cell_m2(wd), ignore_errors=True)
    final = meta.get("final_text") or ""
    answer = Answer.parse(final)
    card = _scoring.dispatch("impact", task=Task.load(task["task_file"]), answer=answer, arm=arm, trial=1)
    return {"task": task["instance_id"], "arm": arm, "model": model, "kind": "impact",
            # "resolved" for an impact cell = every oracle site found (recall 1.0)
            "resolved": card["recall"] >= 0.999, "diff_lines": diff.count("\n"),
            **meta, "setup": setup, "score": card,
            "answer": {"sites": [str(x) for x in answer.sites], "complete": answer.complete,
                       "unresolved": answer.unresolved}}


def run_cell(task: dict, arm: str, model: str, tag: str = "") -> dict:
    if task.get("kind") == "impact":
        return run_impact_cell(task, arm, model)
    repo, wt = _worktree(task)
    try:
        setup = _prepare_build_env(wt, task)
        if arm in ("mason", "mason_walk"):
            meta = _run_mason(wt, task, arm)
            diff = _agent_diff(wt, task)
            _save_diff(task, model, arm, tag, diff)
            _remove_worktree(wt)
            sc = _score(task, diff)
            return {"task": task["instance_id"], "arm": arm, "model": model,
                    "kind": task.get("kind"), "resolved": sc.get("resolved"),
                    "diff_lines": diff.count("\n"), **meta, "setup": setup, "score": sc}
        if task.get("kind") == "seeded_refactor":
            # The agent starts from the broken build, not from base.
            seeded_refactor.apply_mutation(wt, task["mutation"])
        _index_graph(wt, arm, task)
        if model == "local":
            prompt = task["problem_statement"] + TASK_TAIL
            res = run_local_agent.run(
                os.environ.get("LOCAL_MODEL", "qwen3-coder-ctx16k"),
                arm, str(wt), prompt)
            meta = {"turns": res.get("turns"), "wall_s": res.get("wall_s"),
                    "trace": res.get("trace"), "agent_error": res.get("error")}
        else:
            # The task's venv is shared by every arm and trial (it lives
            # outside the worktree). If this agent installed or removed
            # packages, the next cell must not inherit them: drop the venv
            # so it is rebuilt clean, and record that it happened.
            venv = _python_venv(task) if _is_python(task) else None
            before = _venv_fingerprint(venv)
            meta = _run_cloud(model, arm, wt, task)
            if before is not None and _venv_fingerprint(venv) != before:
                meta["venv_modified"] = True
                (venv / ".ready").unlink(missing_ok=True)
        diff = _agent_diff(wt, task)
        _save_diff(task, model, arm, tag, diff)
    finally:
        _remove_worktree(wt)
    # The agent's spend is known by now; a scorer failure (no tests ran,
    # Docker down) must not discard it. resolved stays unknown, not False.
    try:
        sc = _score(task, diff)
    except Exception as e:  # noqa: BLE001
        sc = {"resolved": None, "scorer_error": f"{type(e).__name__}: {str(e)[:300]}"}
    rec = {"task": task["instance_id"], "arm": arm, "model": model,
           "kind": task.get("kind"), "resolved": sc.get("resolved"),
           "diff_lines": diff.count("\n"), **meta, "setup": setup, "score": sc}
    if sc.get("scorer_error"):
        rec["error"] = sc["scorer_error"]
    return rec


def arm_order(seed: str, instance_id: str, arms: list[str]) -> list[str]:
    """Arm order for one task: a seeded shuffle so neither arm always runs
    first (cache state, API latency and time of day drift within a pair),
    reproducible from the seed so a resumed run keeps the same order."""
    order = list(arms)
    random.Random(f"{seed}-{instance_id}").shuffle(order)
    return order


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("--models", default="local,haiku,sonnet")
    ap.add_argument("--arms", default="baseline,prism_g,prism_gstar,engine-b")
    ap.add_argument("--trials", type=int, default=1,
                    help="trials per cell; trial 1 keeps the unsuffixed cell name "
                         "(cache-compatible), trials 2..N write .t<n>.json")
    ap.add_argument("--order", choices=("interleaved", "blocked"), default="interleaved",
                    help="interleaved (default): rounds by trial, rotating task order, seeded "
                         "shuffle of arms per task; blocked: task -> arm -> trial (old order)")
    ap.add_argument("--no-warm", dest="warm", action="store_false",
                    help="skip the per-arm prompt-cache warm-up before an arm's first cell")
    a = ap.parse_args()
    if any(m != "local" for m in a.models.split(",")) and \
            subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        sys.exit("docker is not running: every scorer needs it (start Docker Desktop)")
    tasks = [json.loads((Path("tasks/e2e") / f"{i}.json").read_text())
             for i in json.loads(Path(a.manifest).read_text())]
    # Tasks no fix other than the gold one can pass (build/audit_test_coupling.py)
    # are skipped out loud rather than scored as failures for every arm.
    for t in [t for t in tasks if t.get("invalid_reason")]:
        print(f"  (skipped invalid) {t['instance_id']}: {t['invalid_reason'][:140]}", flush=True)
    tasks = [t for t in tasks if not t.get("invalid_reason")]
    print(f"# {len(tasks)} tasks x {a.arms} x {a.models}", flush=True)
    import os
    wait_on_limit = os.environ.get("E2E_WAIT_ON_LIMIT") == "1"
    sleep_s = int(os.environ.get("E2E_LIMIT_SLEEP", "1200"))
    def cells():
        """Every (model, task, arm, trial) cell in run order. Interleaved (the
        default): round k runs trial k of every task, the task order rotates
        each round, and the arm order is shuffled per (round, task) with a
        fixed seed, so slow drift (API latency, cache state, time of day)
        spreads across arms instead of landing on whichever arm ran as a
        block. Measured 2026-10-06: run as blocks, one arm's five sessions
        drew an unlucky stretch and looked 4x more expensive on identical
        search answers."""
        arms = a.arms.split(",")
        for model in a.models.split(","):
            if a.order == "blocked":
                for task in tasks:
                    for arm in arms:
                        for trial in range(1, a.trials + 1):
                            yield model, task, arm, trial
                continue
            for trial in range(1, a.trials + 1):
                shift = (trial - 1) % max(1, len(tasks))
                for task in tasks[shift:] + tasks[:shift]:
                    order = arms[:]
                    random.Random(f"{trial}-{task['instance_id']}").shuffle(order)
                    for arm in order:
                        yield model, task, arm, trial

    for model, task, arm, trial in cells():
        tag = "" if trial == 1 else f".t{trial}"
        f = OUT / f"{task['instance_id']}.{model}.{arm}{tag}.json"
        if f.exists():
            print(f"  (cached) {f.name}", flush=True); continue
        if a.warm:
            try:
                warm_cache(task, arm, model)
            except Exception as e:  # noqa: BLE001 -- warming is best-effort
                print(f"  (warm-up failed for {arm}: {type(e).__name__}: {str(e)[:120]})", flush=True)
        while True:  # retry the SAME cell across a rate-limit window
            try:
                rec = run_cell(task, arm, model, tag)
                break
            except RateLimited as e:
                (OUT / "PAUSED.json").write_text(json.dumps(
                    {"at": f.name, "reason": str(e)[:200], "ts": int(time.time())}))
                if not wait_on_limit:
                    print(f"  PAUSED at {f.name}: rate-limited", flush=True)
                    sys.exit(42)
                print(f"  RATE-LIMITED at {f.name}; sleeping {sleep_s}s then retrying",
                      flush=True)
                time.sleep(sleep_s)
            except Exception as e:  # noqa: BLE001
                # Fault-isolate a single bad cell (engine-b index failure,
                # maven timeout, apply reject) so a 30h unattended run does
                # not die on one task. Record the error and move on.
                import traceback
                rec = {"task": task["instance_id"], "arm": arm, "model": model,
                       "resolved": False, "error": f"{type(e).__name__}: {str(e)[:200]}"}
                print(f"  ERROR {f.name}: {type(e).__name__}: {str(e)[:120]}", flush=True)
                traceback.print_exc()
                break
        (OUT / "PAUSED.json").unlink(missing_ok=True)
        if rec.get("score", {}).get("scorer_error"):
            # Keep the spend on disk but not under the cached cell name, so a
            # rerun scores the task again instead of skipping it.
            f = f.with_suffix(".scorer-failed.json")
        rec["trial"] = trial
        rec["transcript"] = _preserve_transcript(
            rec.get("session_id"), OUT / "transcripts" / f"{f.stem}.jsonl")
        f.write_text(json.dumps(rec, indent=2))
        print(f"  {model:7} {arm:12} {task['instance_id'][-24:]:24} "
              f"t{trial} resolved={rec['resolved']} turns={rec.get('turns')} "
              f"wall={rec.get('wall_s')}s", flush=True)
    print("# done", flush=True)


if __name__ == "__main__":
    main()
