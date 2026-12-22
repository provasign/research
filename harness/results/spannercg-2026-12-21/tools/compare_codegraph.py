#!/usr/bin/env python3
"""Count SpannerCG files identical to CodeGraph apart from an added license header.

usage: compare_codegraph.py <codegraph checkout at v1.5.0> <spannercg checkout>
SpannerCG adds a "Copyright 2026 Google LLC" block comment to the top of each file; the
first block comment that mentions Copyright/License/SPDX is removed from both sides
before comparing. Files are matched by path.
"""
import os, re, sys

HDR = re.compile(rb"\A\s*/\*\*?.*?(Copyright|License|SPDX).*?\*/\s*", re.S)
CODE = (".ts", ".tsx", ".js", ".mjs", ".cjs")

def files(root, top):
    out = {}
    for d, ds, fs in os.walk(os.path.join(root, top)):
        ds[:] = [x for x in ds if x not in (".git", "node_modules")]
        for f in fs:
            p = os.path.join(d, f)
            out[os.path.relpath(p, root)] = open(p, "rb").read()
    return out

def strip(b):
    return HDR.sub(b"", b, count=1).strip()

cg_root, scg_root = sys.argv[1], sys.argv[2]
for label, top, code_only in (("src/, code files", "src", True), ("src/, all files", "src", False),
                              ("__tests__/, code files", "__tests__", True)):
    cg, scg = files(cg_root, top), files(scg_root, top)
    if code_only:
        cg = {k: v for k, v in cg.items() if k.endswith(CODE)}
        scg = {k: v for k, v in scg.items() if k.endswith(CODE)}
    same = sorted(p for p in scg if p in cg and strip(scg[p]) == strip(cg[p]))
    raw = sum(1 for p in scg if p in cg and scg[p] == cg[p])
    print(f"## {label}: {len(same)} of {len(scg)} SpannerCG files identical to CodeGraph apart from the header"
          f" ({raw} identical including the header)")
    for p in same:
        print("  " + p)
