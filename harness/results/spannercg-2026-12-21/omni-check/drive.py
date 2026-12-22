"""Runs inside the helper container. For one repo: build the graph (a) in the local store
and (b) published to Spanner Omni, read from a second checkout with no local index
(attach mode); replay every recorded graph query against both; save the answers."""
import json, os, shutil, subprocess, sys, time
repo = sys.argv[1]; modes = sys.argv[2].split(",") if len(sys.argv) > 2 else ["local", "omni"]
meta = json.load(open(f"/oc/{repo}/meta.json")); sub = meta["subdir"]
Q = [q for q in json.load(open("/oc/queries.json")) if q["repo"] == repo]
RID = {}
def sh(args, cwd, home, timeout=7200):
    env = dict(os.environ, HOME=home, NO_COLOR="1", CI="1", **(RID if home == "/h/omni" else {}))
    r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr
def fresh(dst):
    shutil.rmtree(dst, ignore_errors=True); os.makedirs(os.path.dirname(dst), exist_ok=True)
    subprocess.run(["cp", "-a", f"/oc/{repo}/src", dst], check=True)
    return os.path.join(dst, sub) if sub else dst
class Mcp:
    def __init__(self, cwd, home):
        self.p = subprocess.Popen(["spannercg", "serve", "--mcp"], cwd=cwd, env=dict(os.environ, HOME=home, **(RID if home == "/h/omni" else {})),
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(f"/oc/{repo}/mcp.err", "a"), text=True)
        self.n = 0
        self.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "replay", "version": "1"}})
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"); self.p.stdin.flush()
    def call(self, method, params):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n"); self.p.stdin.flush()
        while True:
            line = self.p.stdout.readline()
            if not line: raise RuntimeError("mcp server closed")
            m = json.loads(line)
            if m.get("id") == self.n: return m
    def close(self):
        self.p.terminate()
def replay(wd, home):
    m = Mcp(wd, home); out = []
    for q in Q:
        t0 = time.time()
        if q["kind"] == "mcp":
            r = m.call("tools/call", {"name": "spannercg_explore", "arguments": q["args"]})
            res = r.get("result") or {}
            txt = "\n".join(c.get("text", "") for c in res.get("content", [])) if res else json.dumps(r.get("error"))
        else:
            argv = list(q["argv"])
            if home == "/h/omni" and argv[0] != "explore":
                # callers / impact / query read a checkout's local index unless told which shared repo to use
                argv += ["--repo", "bench/" + repo]
            _, txt = sh(["spannercg", *argv], wd, home, 600)
        out.append({"answer": txt, "secs": round(time.time() - t0, 2)})
    m.close(); return out
res = {}; log = {}
scip = f"/oc/{repo}/index.scip"
if "local" in modes:
    wd = fresh(f"/w/local/{repo}"); t0 = time.time()
    rc, o = sh(["spannercg", "index", wd, "--scip", scip], wd, "/h/local")
    log["local_index"] = {"rc": rc, "secs": round(time.time() - t0), "tail": o[-700:]}
    rc, o = sh(["spannercg", "status"], wd, "/h/local", 300); log["local_status"] = o[-600:]
    time.sleep(25)  # let the file watcher settle, or answers carry a transient "edited since last sync" banner
    res["local"] = replay(wd, "/h/local")
if "omni" in modes:
    RID["SPANNERCG_REGISTRY_REPO_ID"] = "bench/" + repo
    wd = fresh(f"/w/plat/{repo}"); t0 = time.time()
    rc, o = sh(["spannercg", "census", "--yes"], wd, "/h/omni"); log["census"] = {"rc": rc, "tail": o[-300:]}
    rc, o = sh(["spannercg", "index", wd, "--scip", scip, "--store-source"], wd, "/h/omni")
    log["omni_index"] = {"rc": rc, "secs": round(time.time() - t0), "tail": o[-1200:]}
    eng = fresh(f"/w/eng/{repo}")
    json.dump({"repoId": "bench/" + repo}, open(os.path.join(eng, "spannercg.json"), "w"))  # the identity file an engineer's clone carries
    log["eng_has_local_index"] = os.path.exists(os.path.join(eng, ".spannercg"))
    rc, o = sh(["spannercg", "status"], eng, "/h/omni", 300); log["eng_status"] = o[:900]
    time.sleep(25)
    RID.clear()  # readers attach by spannercg.json alone
    res["omni"] = replay(eng, "/h/omni")
    log["eng_has_local_index_after"] = os.path.exists(os.path.join(eng, ".spannercg"))
json.dump({"log": log, "answers": res}, open(f"/oc/{repo}/replay.json", "w"))
for k, v in log.items(): print(k, "::", (json.dumps(v) if not isinstance(v, str) else v)[-420:].replace("\\n", " | "))
