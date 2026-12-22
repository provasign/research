#!/usr/bin/env python3
"""Copy benchmark result folders into a publishable package (2026-12-21).

    python3 build/publish_results.py <dest> <src-dir>[=<name>] ...

Claude Code session transcripts carry the operator's account context: the
email address (session_context), the full request payloads with the user's
global instructions (api-request-*), the prompt snapshots with installed
skills and agents, and home-directory paths. The package keeps what is
evidence -- the prompt, every assistant message and tool call, every tool
result, the steering files and hook output the agent saw -- and drops the
account records. Every text file then has the home directory, user name and
email replaced, and the run stops if any of them is still present.

Costs are not affected: per-request token counts are already in each
results.json (usage.transcript.per_request), which is copied whole.
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

HOME = str(Path.home())
USER = Path.home().name
KEEP_TYPES = {"user", "assistant", "system", "summary"}
KEEP_ATTACHMENTS = {"instructions", "mcp_instructions_delta", "hook_success", "hook_error",
                    "deferred_tools_delta", "date", "edited_text_file", "file"}


def secrets() -> list[str]:
    found = set()
    for cmd in (["git", "config", "user.email"],):
        try:
            import subprocess
            v = subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
            if v:
                found.add(v)
        except OSError:
            pass
    extra = os.environ.get("PUBLISH_REDACT", "")
    found.update(x for x in extra.split(",") if x)
    return sorted(found)


SECRETS = secrets()


def scrub(text: str) -> str:
    for s in SECRETS:
        text = text.replace(s, "<redacted>")
    text = text.replace(HOME, "~")
    text = text.replace(f"-Users-{USER}-", "-Users-user-")
    text = text.replace(USER, "user")  # also inside mangled names (_Users_<name>_...)
    return text


def transcript(src: Path, dst: Path) -> None:
    out = []
    for line in src.open():
        try:
            j = json.loads(line)
        except Exception:
            continue
        t = j.get("type")
        if t == "attachment":
            a = j.get("attachment") or {}
            if a.get("type") not in KEEP_ATTACHMENTS:
                continue
            if a.get("type") == "instructions":
                # only instruction files inside the task checkout (the tool's own steering)
                a["files"] = [f for f in a.get("files") or [] if "/e2e-run-" in f.get("path", "")]
                if not a["files"]:
                    continue
        elif t not in KEEP_TYPES:
            continue
        out.append(scrub(json.dumps(j)))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(out) + "\n")


def copy_tree(src: Path, dst: Path) -> None:
    for p in sorted(src.rglob("*")):
        if p.is_dir():
            continue
        rel = p.relative_to(src)
        q = dst / rel
        q.parent.mkdir(parents=True, exist_ok=True)
        if p.suffix == ".jsonl":
            transcript(p, q)
        elif p.suffix in (".json", ".md", ".log", ".out", ".txt", ".diff", ".sh", ".py"):
            q.write_text(scrub(p.read_text(errors="replace")))
        else:
            shutil.copy2(p, q)


def leak_check(root: Path) -> list[str]:
    bad = []
    needles = SECRETS + [HOME, USER]
    for p in root.rglob("*"):
        if p.is_file():
            t = p.read_text(errors="ignore")
            for n in needles:
                if n and n in t:
                    bad.append(f"{p}: {n[:3]}...")
    return bad


def main():
    dest = Path(sys.argv[1])
    for spec in sys.argv[2:]:
        src, _, name = spec.partition("=")
        src = Path(src)
        copy_tree(src, dest / (name or src.name))
    bad = leak_check(dest)
    if bad:
        print("LEAK CHECK FAILED:\n" + "\n".join(bad[:20]))
        sys.exit(1)
    print(f"published {dest}: leak check clean ({len(SECRETS)} secret strings, home path, user name)")


if __name__ == "__main__":
    main()
