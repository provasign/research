"""Compare replayed graph answers: local store vs Spanner Omni (a checkout with no local
index, attached by spannercg.json) vs what the benchmark recorded. Only absolute checkout
prefixes are normalised."""
import collections, difflib, json, os, re, sys
B = os.path.dirname(os.path.abspath(__file__))
Q = json.load(open(B + "/queries.json")); kinds = collections.Counter(); rec = collections.Counter()
def norm(s):
    return [l.rstrip() for l in re.sub(r"/(?:w/(?:local|eng|plat)/[a-z]+|private/var/folders/\S*?/e2e-run-[a-z0-9_]+)", "<ROOT>", s).strip().splitlines()]
for repo in ("guava", "typeorm", "jackson", "django", "grafana"):
    r = json.load(open(f"{B}/{repo}/replay.json"))["answers"]; qs = [q for q in Q if q["repo"] == repo]
    for i, q in enumerate(qs):
        lo, om = norm(r["local"][i]["answer"]), norm(r["omni"][i]["answer"])
        sub = "explore" if q["kind"] == "mcp" or q["argv"][0] == "explore" else q["argv"][0]
        label = (q["args"]["query"] if q["kind"] == "mcp" else " ".join(q["argv"]))[:70]
        if not q.get("piped"): rec[norm(q["recorded"]) == lo] += 1
        if lo == om:
            kinds[(sub, "identical")] += 1; verdict = "identical"
        else:
            d = [x for x in difflib.unified_diff(lo, om, lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))]
            verdict = ("file-count banner only" if all("files indexed" in x for x in d)
                       else "index timestamps only" if all('"updatedAt"' in x for x in d) else "CONTENT DIFFERS")
            kinds[(sub, verdict)] += 1
        print(f"{repo:8s} {q['kind']:3s} {sub:8s} {verdict:24s} local {sum(map(len, lo)):7d} ch  omni {sum(map(len, om)):7d} ch  {label}")
print()
for k, v in sorted(kinds.items()): print(f"{k[0]:8s} {k[1]:24s} {v}")
print(f"answers the benchmark recorded whole, identical to the local-store replay: {rec[True]} of {rec[True] + rec[False]}")
