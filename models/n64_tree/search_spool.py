"""Layout search for the spool connectors (2026-12-02, second pass: smallest gaps).

Each controller sits 5.2 - ZF mm out from its mount (cable spool between), so the four are
re-packed. Grid over the mount positions; pair distances in each part's own frame (KD-trees
built once) and tabulated per pair, so combining is cheap.
Rules: controllers >= CC apart, each cable space (back plate outline swept over the spool)
>= EC from other controllers and >= EE from other cable spaces, controllers >= LOW above the
table, front mount on the trunk below the top (hF <= hT - 17).
Goal: the user wants them close, so minimise the sum of the neighbour gaps (T-F, T-L, T-R, F-L,
F-R; L and R are mirror images), then the bounding box. Prints the best few; writes nothing.

Run: .venv\\Scripts\\python.exe models\\n64_tree\\search_spool.py
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arrange as A  # noqa: E402

CC, EC, EE, LOW, CAP = 6.0, 4.0, 4.0, A.P["base_h_mm"] + 6.0, 80.0
rng = np.random.default_rng(0)

ctrl = trimesh.util.concatenate([trimesh.load(A.REFS / "n64_controller_front_80k.stl"),
                                 trimesh.load(A.REFS / "n64_controller_back_80k.stl")])
Mp = np.eye(4); Mp[:3, :3] = A.R_PLUG; Mp[:3, 3] = A.T_PLUG
env = A.cable_envelope(); env.apply_transform(Mp)          # scan frame
cpts = ctrl.vertices[rng.choice(len(ctrl.vertices), 8000, replace=False)]
epts = env.sample(2500)
kc, ke = cKDTree(cpts), cKDTree(epts)
ROT = {"T": A.frame((0, 0, 1), (0, 1, 0)), "F": A.frame((0, -1, 0), (0, 0, 1)),
       "L": A.frame((-1, 0, 0), (0, 0, 1)), "R": A.frame((1, 0, 0), (0, 0, 1))}


def M(name, p):
    return A.tf(ROT[name], p)


def pair(Ma, Mb):
    """Controller gap (capped at CAP), or None if a rule fails."""
    Mrel = np.linalg.inv(Mb) @ Ma
    c = cpts @ Mrel[:3, :3].T + Mrel[:3, 3]
    e = epts @ Mrel[:3, :3].T + Mrel[:3, 3]
    if ke.query(e, distance_upper_bound=EE)[0].min() < EE:
        return None
    if kc.query(e, distance_upper_bound=EC)[0].min() < EC or ke.query(c, distance_upper_bound=EC)[0].min() < EC:
        return None
    g = kc.query(c, distance_upper_bound=CAP)[0].min()
    return None if g < CC else min(g, CAP)


def box(Mk):
    pts = np.vstack([cpts, epts]) @ Mk[:3, :3].T + Mk[:3, 3]
    return pts.min(0), pts.max(0)


dF = A.P["front_reach_mm"]
HT = np.arange(130, 201, 5.0)
YT = np.arange(0, 49, 8.0)
HF = np.arange(110, 181, 5.0)
DS = np.arange(14, 63, 6.0)
YS = np.arange(-20, 61, 10.0)
HS = np.arange(120, 231, 8.0)

fbox = {h: box(M("F", (0, -dF, h))) for h in HF}
HF = [h for h in HF if fbox[h][0][2] >= LOW]
print("front heights allowed:", [float(h) for h in HF])

sides = []
for s in itertools.product(DS, YS, HS):
    Ml = M("L", (-s[0], s[1], s[2]))
    if box(Ml)[0][2] >= LOW and pair(Ml, M("R", (s[0], s[1], s[2]))) is not None:
        sides.append(s)
print("side positions allowed:", len(sides))
fs = {}
for s in sides:
    Ml = M("L", (-s[0], s[1], s[2]))
    for hF in HF:
        g = pair(M("F", (0, -dF, hF)), Ml)
        if g is not None:
            fs[(hF,) + s] = g
print("front/side pairs ok:", len(fs))

best = []
for hT, yT in itertools.product(HT, YT):
    Mt = M("T", (0, yT, hT))
    tb = box(Mt)
    tf_ = {hF: pair(Mt, M("F", (0, -dF, hF))) for hF in HF if hF <= hT - 17}
    tf_ = {h: g for h, g in tf_.items() if g is not None}
    if not tf_:
        continue
    for s in sides:
        if not any((hF,) + s in fs for hF in tf_):
            continue
        gl = pair(Mt, M("L", (-s[0], s[1], s[2])))
        if gl is None:
            continue
        gr = pair(Mt, M("R", (s[0], s[1], s[2])))
        if gr is None:
            continue
        lb, rb = box(M("L", (-s[0], s[1], s[2]))), box(M("R", (s[0], s[1], s[2])))
        for hF, gtf in tf_.items():
            gfs = fs.get((hF,) + s)
            if gfs is None:
                continue
            bs = [tb, fbox[hF], lb, rb]
            lo = np.min([b[0] for b in bs], 0); hi = np.max([b[1] for b in bs], 0)
            lo[2] = 0.0
            gaps = (gtf, gl, gr, gfs, gfs)
            best.append((sum(gaps), float(np.prod(hi - lo)), tuple(int(round(g)) for g in gaps),
                         tuple(int(round(v)) for v in hi - lo), dict(hT=hT, yT=yT, hF=hF, dS=s[0], yS=s[1], hS=s[2])))
best.sort(key=lambda b: (round(b[0] / 5), b[1]))
print("gaps are T-F, T-L, T-R, F-L, F-R (capped at %d)" % CAP)
for g, v, gaps, ext, p in best[:15]:
    print("sum %3.0f  gaps %s  box %s  %s" % (g, gaps, ext, {k: float(x) for k, x in p.items()}))
