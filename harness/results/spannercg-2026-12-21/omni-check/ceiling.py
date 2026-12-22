"""Inside the helper container, on the local-store indexes: what do SpannerCG's own
callers / impact / query commands return for each impact question's target, scored
against the oracle with no agent involved. Site = "<file>:<enclosing symbol name>"."""
import json, os, subprocess, sys
T = json.load(open("/oc/tasks.json")); META = {}
def run(wd, argv):
    r = subprocess.run(["spannercg", *argv], cwd=wd, env=dict(os.environ, HOME="/h/local", NO_COLOR="1", CI="1"),
                       capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    return r.stdout
def js(wd, argv):
    o = run(wd, argv)
    try: return json.loads(o)
    except Exception: return None
def nodes(o):
    """every {name, filePath} object anywhere in a JSON answer"""
    out = []
    def walk(x):
        if isinstance(x, dict):
            if "filePath" in x and "name" in x and x.get("kind") not in ("file", "import", "namespace"): out.append((x["filePath"], x["name"], x.get("kind")))
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(o); return out
rows = []
for tid, t in T.items():
    if len(sys.argv) > 1 and t["repo"] not in sys.argv[1:]: continue
    meta = json.load(open(f"/oc/{t['repo']}/meta.json")); wd = f"/w/local/{t['repo']}" + ("/" + meta["subdir"] if meta["subdir"] else "")
    oracle = set(t["oracle"]); best = {}
    for name in t["names"]:
        bare = name.split(".")[-1]
        cands = {
            f"callers {name}": (["callers", name, "--limit", "5000"], None),
            f"impact {name} --depth 1": (["impact", name, "--depth", "1"], None),
            f"impact {name} --depth 2": (["impact", name, "--depth", "2"], None),
        }
        for label, (argv, _) in cands.items():
            j = js(wd, argv + ["-j"]); txt = run(wd, argv)
            sites = {f"{f}:{n}" for f, n, k in nodes(j)} if j is not None else set()
            hit = len(sites & oracle)
            rows.append((tid, label, len(oracle), len(sites), hit, round(len(txt) / 1024, 1)))
        # the union a careful agent could assemble: callers of the bare name + every method declaration with that name
        j1 = js(wd, ["callers", bare, "--limit", "5000", "-j"]); j2 = js(wd, ["query", bare, "--limit", "5000", "--kind", "method", "--json"]) or js(wd, ["query", bare, "--limit", "5000", "--json"])
        decl = {f"{f}:{n}" for f, n, k in nodes(j2) if n == bare} if j2 is not None else set()
        sites = ({f"{f}:{n}" for f, n, k in nodes(j1)} if j1 is not None else set()) | decl
        kb = (len(run(wd, ["callers", bare, "--limit", "5000"])) + len(run(wd, ["query", bare, "--limit", "5000", "--kind", "method"]))) / 1024
        rows.append((tid, f"callers {bare} + declarations named {bare}", len(oracle), len(sites), len(sites & oracle), round(kb, 1)))
json.dump(rows, open("/oc/ceiling.json", "w"))
for r in rows:
    tid, label, n, got, hit, kb = r
    print(f"{tid:28s} {label:55s} oracle {n:3d}  listed {got:4d}  found {hit:3d}  recall {hit/n:.2f}  precision {(hit/got if got else 0):.2f}  {kb:6.1f} KB")
