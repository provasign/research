"""Host prep for the Omni equivalence check: one standalone checkout per repo at the
benchmark pin, plus the same SCIP artifact the benchmark built."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, "runners")
import run_arms, run_e2e
OUT = Path.home() / ".cache/prism-bench-bin/omni-check"
SCIP = str(Path.home() / ".cache/prism-bench-bin/scip-tools/build-scip.sh")
REPS = {"jackson": "jackson-serialize", "typeorm": "typeorm-driver-escape", "django": "django-quotename",
        "guava": "guava-forwarding-delegate", "grafana": "grafana-querydata-impact"}
for name, tid in REPS.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    t = run_arms.load_task(tid); d = OUT / name; src = d / "src"
    if (d / "index.scip").exists(): print(name, "already prepared"); continue
    shutil.rmtree(d, ignore_errors=True); src.mkdir(parents=True)
    a = subprocess.Popen(["git", "-C", t["repo_path"], "archive", t["base_commit"]], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(src)], stdin=a.stdout, check=True); a.wait()
    for c in (["init", "-q"], ["add", "-A"], ["-c", "user.name=bench", "-c", "user.email=bench@example.invalid", "commit", "-q", "-m", "pin " + t["base_commit"]]):
        subprocess.run(["git", "-C", str(src), *c], check=True)
    wd = src / t["subdir"] if t.get("subdir") else src
    env, _ = run_e2e._agent_env(wd, t)
    if t.get("lang") in ("ts", "js"): run_e2e._npm_ci_impact(wd, t)
    so = Path(tempfile.mkdtemp(prefix="omni-scip-"))
    r = subprocess.run([SCIP, str(wd), str(so), t.get("lang") or "python"], cwd=wd, env=env, capture_output=True, text=True, timeout=3600)
    arts = sorted(so.glob("*.scip"))
    if r.returncode != 0 or not arts: print(name, "SCIP FAILED", (r.stdout + r.stderr)[-500:]); continue
    shutil.copy(arts[0], d / "index.scip")
    dirty = subprocess.run(["git", "-C", str(src), "status", "--porcelain"], capture_output=True, text=True).stdout
    (d / "meta.json").write_text(json.dumps({"task": tid, "pin": t["base_commit"], "subdir": t.get("subdir") or "", "lang": t.get("lang"), "dirty": dirty[:300]}))
    print(name, "ok scip", (d / "index.scip").stat().st_size, "dirty:", repr(dirty[:120]))
