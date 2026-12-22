#!/usr/bin/env python3
"""PreToolUse hook for the spannercg_forced arm (2026-12-21, copied from
forced_prism_guard.py): code discovery goes through SpannerCG. Denies the Grep and Glob tools, and Bash commands that start a
search (grep, rg, ag, ack, find, git grep) at the head of a command. A grep that
filters piped output (`npx tsc | grep error`) is not discovery and is allowed.
Harness-only: this measures what happens when the agent has to use SpannerCG; it
is not shipped behaviour."""
import json
import re
import shlex
import sys

REASON = (
    "In this session code search goes through SpannerCG. Call the "
    "spannercg_explore tool with a natural-language question or the symbol and "
    "file names you need: it returns their verbatim line-numbered source, the "
    "call paths between them and their dependents. Treat returned source as "
    "already read. The shell command `spannercg explore \"<names or question>\"` "
    "prints the same answer."
)
# spannercg_tools_forced: the callers and impact tools are switched on as well.
REASON_TOOLS = (
    "In this session code search goes through SpannerCG. Use its tools: "
    "spannercg_callers lists every caller of a symbol, spannercg_impact lists what "
    "a change to a symbol affects, and spannercg_explore answers a natural-language "
    "question or returns the verbatim line-numbered source, call paths and "
    "dependents of the symbols and files you name. Treat returned source as "
    "already read. The shell commands `spannercg callers <symbol>`, "
    "`spannercg impact <symbol>` and `spannercg explore \"<names or question>\"` "
    "print the same answers."
)
SEARCH = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "find"}


def heads(command: str):
    """First word of each command that does not read from a pipe."""
    for seg in re.split(r"&&|\|\||;|\n|\$\(|`", command):
        first = seg.split("|")[0].strip()
        words = first.split()
        while words and ("=" in words[0] and not words[0].startswith("-")):
            words = words[1:]  # FOO=bar cmd
        if words and words[0] in ("xargs", "time", "command", "sudo"):
            words = words[1:]
        # grep over a scratch file (a saved tsc log) is not code search
        try:
            parsed = shlex.split(first)
        except ValueError:
            parsed = words
        scratch = [w for w in parsed[1:] if not w.startswith("-")][1:]
        if scratch and all(w.startswith(("/tmp/", "/private/tmp/")) for w in scratch):
            continue
        if words:
            yield words[0].rsplit("/", 1)[-1], words[1:2]
        # xargs grep after a pipe is still a search over files
        for piped in seg.split("|")[1:]:
            w = piped.split()
            if len(w) >= 2 and w[0] == "xargs" and w[1] in SEARCH:
                yield w[1], []


def denied(tool: str, inp: dict) -> bool:
    if tool in ("Grep", "Glob"):
        return True
    if tool != "Bash":
        return False
    for head, rest in heads(inp.get("command", "")):
        if head in SEARCH or (head == "git" and rest[:1] == ["grep"]):
            return True
    return False


def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    if denied(ev.get("tool_name", ""), ev.get("tool_input") or {}):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON_TOOLS if sys.argv[1:2] == ["tools"] else REASON}}))


if __name__ == "__main__":
    main()
