#!/usr/bin/env python3
"""N-arm cost runner (2026-12-21): run_ttl's isolated no-cache method for more
than two arms, one task at a time.

    python3 -u runners/run_arms.py --manifest <manifest> --out-dir <dir> \
        --arms native,prism_cli,spannercg --spend-cap 60

Every cell runs with DISABLE_PROMPT_CACHING=1 and is repriced from its
per-request tokens (usage_account.reprice), startup apart from task cost, the
same as run_ttl --no-cache. The first arm is the reference; every other arm is
reported against it. Cells of one task run back to back in a seeded order.

Stops on: any cell error, a cell that used the prompt cache, the spend cap
(sum of the raw uncached bill), free disk under the floor, or a resolve loss
of --stop-arm (reference solved, that arm did not). Resolve losses of other
arms are logged and the run continues. Resumable per cell.
"""
import sys as _sys, os as _os
_H = _os.path.dirname(_os.path.abspath(__file__))
for _d in (_os.path.dirname(_H), _H):
    if _d not in _sys.path:
        _sys.path.insert(0, _d)

import argparse
import hashlib
import json
import os
import random
import shutil
import time
from pathlib import Path

os.environ["DISABLE_PROMPT_CACHING"] = "1"

import run_e2e
from run_ttl import cell_summary, run_with_retry, task_usd


LANG = {"typescript": "ts", "javascript": "js"}


def load_task(i: str) -> dict:
    """An e2e task, or a change-impact task from tasks/manual put in e2e shape."""
    e2e = Path("tasks/e2e") / f"{i}.json"
    if e2e.exists():
        return json.loads(e2e.read_text())
    f = Path("tasks/manual") / f"{i}.json"
    t = json.loads(f.read_text())
    top = run_e2e.docker_eval._sh("git", "-C", t["repo"], "rev-parse", "--show-toplevel").strip()
    sub = os.path.relpath(os.path.realpath(t["workdir"]), os.path.realpath(top))
    task = {"instance_id": t["id"], "kind": "impact", "repo": Path(top).name, "repo_path": top,
            "subdir": None if sub == "." else sub, "base_commit": t["pin"],
            "lang": LANG.get(t["lang"], t["lang"]), "language": "impact",
            "problem_statement": t["prompt"], "task_file": str(f), "patch": "x" * len(t["ground_truth"]),
            "test_modules": []}
    if task["lang"] == "go":
        task["go_version"] = [1, 26]
    if t["id"].startswith("grafana-"):
        task["prism_allow_heuristic"] = True
    return task


def write_summary(out: Path, results: dict, arms: list) -> str:
    ref, others = arms[0], arms[1:]
    rows = [(k, v) for k, v in results.items() if not k.startswith("_")]
    done = []
    for k, v in rows:
        c = {x["arm"]: x for x in v["cells"].values()}
        if all(a in c and task_usd(c[a]) is not None for a in arms):
            done.append((k, c))
    lines = [f"# {out.name}", "", f"meta: {json.dumps(results.get('_meta'))}", "",
             "| task | " + " | ".join(f"{a} task@5m" for a in arms) + " | "
             + " | ".join(f"{a}/{ref}" for a in others) + " | solved (" + ", ".join(arms) + ") |",
             "|---|" + "---:|" * (len(arms) + len(others)) + "---|"]
    tot = {a: {"task5": 0.0, "task1": 0.0, "st5": 0.0, "solved": 0, "api": 0, "out": 0, "wins": 0} for a in arms}
    for k, c in done:
        n = task_usd(c[ref])
        for a in arms:
            t, x = tot[a], c[a]
            t["task5"] += task_usd(x); t["task1"] += task_usd(x, "1h")
            t["st5"] += x["repriced"]["5m"]["startup_usd"]
            t["solved"] += bool(x.get("resolved")); t["api"] += x.get("api_calls") or 0
            t["out"] += x.get("tokens_out") or 0
            t["wins"] += task_usd(x) < n
        lines.append(f"| {k} | " + " | ".join(f"{task_usd(c[a]):.4f}" for a in arms) + " | "
                     + " | ".join(f"{task_usd(c[a]) / n:.2f}" for a in others) + " | "
                     + ", ".join("yes" if c[a].get("resolved") else "no" for a in arms) + " |")
    lines += ["", f"complete tasks: {len(done)} of {len(rows)}"]
    if done:
        r = tot[ref]
        for a in arms:
            t = tot[a]
            lines.append(
                f"{a}: solved {t['solved']}/{len(done)}; TASK cost @5m ${t['task5']:.3f}"
                + (f" ({t['task5'] / r['task5']:.3f}x {ref}; cheaper on {t['wins']}/{len(done)})" if a != ref else "")
                + f"; @1h ${t['task1']:.3f}"
                + (f" ({t['task1'] / r['task1']:.3f}x)" if a != ref else "")
                + f"; STARTUP per cell @5m ${t['st5'] / len(done):.4f}; model requests {t['api']}; output tokens {t['out']}")
    sc = [(a, [c[a]["score"] for _, c in done if c[a].get("score")]) for a in arms]
    if any(v for _, v in sc):
        lines += ["", "site-list scores (impact tasks): mean recall / mean precision / mean F1"]
        for a, v in sc:
            if v:
                n = len(v)
                lines.append(f"{a}: recall {sum(x['recall'] for x in v) / n:.3f}, precision "
                             f"{sum(x['precision'] for x in v) / n:.3f}, F1 {sum(x['f1'] for x in v) / n:.3f} over {n} tasks")
    unscored = [(k, x["arm"]) for k, v in rows for x in v["cells"].values() if x.get("resolved") is None]
    lines += [f"cells with unknown result (scorer failed): {len(unscored)} {unscored}", ""]
    text = "\n".join(lines)
    (out / "SUMMARY.md").write_text(text)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--arms", required=True, help="comma list; the first is the reference arm")
    ap.add_argument("--stop-arm", default="prism_cli")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--order-seed", default="")
    ap.add_argument("--tasks", default="", help="comma list of instance ids (default: the whole manifest)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--largest-first", action="store_true",
                    help="run the remaining tasks largest gold patch first (default: smallest first)")
    ap.add_argument("--max-new", type=int, default=0,
                    help="planned checkpoint: stop after this many tasks completed in this invocation")
    ap.add_argument("--spend-cap", type=float, default=45.0, help="stop when the raw uncached bill reaches this")
    ap.add_argument("--disk-floor-gib", type=float, default=150.0)
    a = ap.parse_args()

    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    results_path, log_path = out / "results.json", out / "run.log"
    arms = [x for x in a.arms.split(",") if x]
    seed = a.order_seed or out.name

    def log(msg):
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
        print(line, flush=True)
        with log_path.open("a") as f:
            f.write(line + "\n")

    manifest = json.loads(Path(a.manifest).read_text())
    if a.tasks:
        manifest = [i for i in a.tasks.split(",") if i]
    tasks = [load_task(i) for i in manifest]
    for t in [t for t in tasks if t.get("invalid_reason")]:
        log(f"(skipped invalid) {t['instance_id']}: {t['invalid_reason'][:140]}")
    tasks = [t for t in tasks if not t.get("invalid_reason")]
    tasks.sort(key=lambda t: len(t.get("patch") or ""), reverse=a.largest_first)
    if a.limit:
        tasks = tasks[:a.limit]

    results = json.loads(results_path.read_text()) if results_path.exists() else {}
    prism_bin = os.environ.get("PRISM_INIT_BIN") or "prism (PATH)"
    sha = hashlib.sha256(Path(prism_bin).read_bytes()).hexdigest()[:16] if os.path.isfile(prism_bin) else None
    scg = run_e2e.SPANNERCG_BIN_DIR / "spannercg"
    results.setdefault("_meta", {}).update({
        "manifest": a.manifest, "tasks": len(tasks), "arms": arms, "model": a.model,
        "claude_version": run_e2e.usage_account.claude_version(), "prism_bin": prism_bin, "prism_sha256": sha,
        "spannercg_bin": str(scg) if "spannercg" in arms else None,
        "spannercg_scip_cmd": os.environ.get("SPANNERCG_SCIP_CMD"),
        "order_seed": seed, "cache_mode": "no-cache (DISABLE_PROMPT_CACHING=1, repriced)",
        "started": time.strftime("%Y-%m-%d %H:%M:%S")})
    log(f"start: {len(tasks)} tasks x {arms}, model={a.model}, claude={results['_meta']['claude_version']}, "
        f"seed={seed}, prism={prism_bin} ({sha}), spend cap ${a.spend_cap}")

    def spent():
        return sum((x.get("cost_usd") or 0) for k, v in results.items() if not k.startswith("_")
                   for x in v["cells"].values())

    def n_cells(t):
        return len((results.get(t["instance_id"]) or {}).get("cells") or {})

    # Finished tasks are not run again; a task some arms already ran goes first.
    n_before = sum(1 for t in tasks if n_cells(t) >= len(arms))
    tasks = [t for t in tasks if 0 < n_cells(t) < len(arms)] + [t for t in tasks if n_cells(t) == 0]
    n_total = n_before + len(tasks)
    for n_new, task in enumerate(tasks, 1):
        n_task = n_before + n_new
        if a.max_new and n_new > a.max_new:
            log(f"STOP: planned checkpoint after {a.max_new} tasks in this invocation")
            log(write_summary(out, results, arms))
            return
        iid = task["instance_id"]
        free = shutil.disk_usage(Path.home()).free / 2**30
        if free < a.disk_floor_gib:
            log(f"STOP: free disk {free:.0f} GiB is under the {a.disk_floor_gib:.0f} GiB floor")
            return
        if spent() >= a.spend_cap:
            log(f"STOP: spend cap reached (raw bill ${spent():.2f} >= ${a.spend_cap})")
            return
        row = results.setdefault(iid, {"lang": task.get("lang"), "cells": {}})
        order = list(arms)
        random.Random(f"{seed}-{iid}").shuffle(order)
        row["order"] = order
        for arm in order:
            key = f"{arm}/nocache"
            if key in row["cells"]:
                continue
            log(f"-- {iid} {arm}")
            rec = run_with_retry(task, arm, a.model, log)
            rec["transcript"] = run_e2e._preserve_transcript(
                rec.get("session_id"), out / "transcripts" / f"{iid}.{a.model}.{arm}.jsonl")
            c = {**cell_summary(rec), "ttl": "nocache", "arm": arm, "setup": rec.get("setup"),
                 "diff_lines": rec.get("diff_lines")}
            if rec.get("kind") == "impact" and rec.get("score"):
                c["score"] = {k: rec["score"].get(k) for k in ("recall", "precision", "f1", "missed", "extra",
                                                                "claimed_complete", "overconfident")}
                c["answer"] = rec.get("answer")
            if arm.startswith("spannercg"):
                c["spannercg_index"] = dict(run_e2e.SPANNERCG_LAST)
            pr = ((rec.get("usage") or {}).get("transcript") or {}).get("per_request") or []
            c["repriced"] = {t: run_e2e.usage_account.reprice(pr, t, rec.get("model")) for t in ("5m", "1h")}
            if c["error"]:
                # An errored cell is not kept: the next start runs it again.
                (out / "errors").mkdir(exist_ok=True)
                (out / "errors" / f"{iid}.{arm}.{int(time.time())}.json").write_text(json.dumps(c, indent=2))
                log(f"   {arm}: ERROR {c['error'][:300]}")
                log(f"STOP: cell error on {iid} {arm}")
                return
            row["cells"][key] = c
            results_path.write_text(json.dumps(results, indent=2))
            t5 = task_usd(c)
            sco = c.get("score")
            if sco:
                log(f"   {arm}: recall={sco['recall']:.3f} precision={sco['precision']:.3f} f1={sco['f1']:.3f} "
                    f"missed={len(sco['missed'])} extra={len(sco['extra'])}")
            log(f"   {arm}: resolved={c['resolved']} task@5m=${t5 and round(t5, 4)} "
                f"startup@5m=${c['repriced']['5m'].get('startup_usd')} raw=${c['cost_usd']} "
                f"api_calls={c['api_calls']} out_tokens={c['tokens_out']} wall={c['wall_s']}s tools={c['tool_trace']}")
            if (c["cache_write"] or 0) or (c["cache_read"] or 0):
                log(f"STOP: {iid} {arm} still used the prompt cache (write={c['cache_write']} read={c['cache_read']})")
                return
        cells = {x["arm"]: x for x in row["cells"].values()}
        ref = cells[arms[0]]
        log(f"TASK {n_task}/{n_total} {iid}: " + " | ".join(
            f"{arm} {'solved' if cells[arm]['resolved'] else 'FAILED'} ${task_usd(cells[arm]):.4f}"
            + (f" ({task_usd(cells[arm]) / task_usd(ref):.2f}x)" if arm != arms[0] else "")
            + f" req {cells[arm]['api_calls']}"
            + (f" R{cells[arm]['score']['recall']:.2f}/P{cells[arm]['score']['precision']:.2f}" if cells[arm].get("score") else "")
            for arm in arms)
            + f" | raw spend ${spent():.2f} | free {free:.0f} GiB")
        write_summary(out, results, arms)
        for arm in arms[1:]:
            if ref["resolved"] and not cells[arm]["resolved"]:
                if arm == a.stop_arm and not row.get("adjudication"):
                    log(f"STOP: resolve loss on {iid} ({arms[0]} solved, {arm} did not)")
                    return
                log(f"   RESOLVE LOSS {iid}: {arms[0]} solved, {arm} did not")
    log(write_summary(out, results, arms))
    log("DONE")


if __name__ == "__main__":
    main()
