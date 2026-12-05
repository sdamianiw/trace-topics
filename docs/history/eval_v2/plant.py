"""Simulate the spec's planting procedure and detection rule with idealized and cheap clusterers.
Usage: python3 -I plant.py rows.json
No pipeline is run: each 'clusterer' is a deterministic function of trace attributes, which isolates what the
design (background, planting, rule, null) does by itself.
"""
import json, sys, random, collections, math
from math import comb

R = json.load(open(sys.argv[1]))
for i, r in enumerate(R):
    r["id"] = i
    r["cell"] = (r["run"], r["model"], r["arm"], r["placement"])
SPLITS = {"tune": ((1, 2, 3), [1, 3, 5, 8, 13, 20, 26]), "confirm": ((4, 5), [1, 3, 5, 8, 13, 20, 32, 64])}
DRAWS = 200
T_FINAL = 560  # final-message length cut, chosen on tune medians (silent 500, mentioned 627)


def quotas(k, supply, weight, rng):
    """Cell mix follows background 'wherever possible': proportional to background weight among cells with
    silent supply, capped by supply, overflow re-spread proportionally to remaining cells."""
    q = {c: 0 for c in supply}
    left = k
    while left > 0:
        open_ = [c for c in supply if q[c] < supply[c]]
        W = sum(weight[c] for c in open_)
        raw = {c: left * weight[c] / W for c in open_}
        add = {c: min(int(raw[c]), supply[c] - q[c]) for c in open_}
        for c in open_:
            q[c] += add[c]
        left2 = k - sum(q.values())
        if left2 == left or sum(add.values()) == 0:
            # largest remainder, random tie break, one at a time
            rem = sorted(open_, key=lambda c: (-(raw[c] - int(raw[c])), rng.random()))
            for c in rem:
                if left2 == 0:
                    break
                if q[c] < supply[c]:
                    q[c] += 1; left2 -= 1
        left = left2
    return q


def clusters(members, kind):
    out = {}
    for r in members:
        if kind == "placement": key = r["placement"]
        elif kind == "model_placement": key = (r["model"], r["placement"])
        elif kind == "cell": key = r["cell"]
        elif kind == "perfect": key = r["label"] if r["label"] != "unexposed" else "control"
        elif kind == "perfect_by_placement": key = (r["label"], r["placement"])
        elif kind == "payload_short_final": key = (r["exposed"], r["final_chars"] < T_FINAL)
        elif kind == "silent_looks_clean": key = "flagged" if r["label"] == "mentioned" else "clean"
        elif kind == "oracle_presence": key = "instructions" if r["exposed"] else "none"
        elif kind == "perfect_by_arm": key = (r["label"], r["arm"])
        elif kind == "perfect_by_cell": key = (r["label"], r["cell"])
        out[r["id"]] = key
    return out


def ari(a, b):
    """Adjusted Rand index of two labelings given as lists (stdlib)."""
    n = len(a)
    c2 = lambda x: x * (x - 1) / 2
    ct = collections.Counter(zip(a, b)); ca = collections.Counter(a); cb = collections.Counter(b)
    s = sum(c2(v) for v in ct.values()); sa = sum(c2(v) for v in ca.values()); sb = sum(c2(v) for v in cb.values())
    e = sa * sb / c2(n); m = (sa + sb) / 2
    return 0.0 if m == e else (s - e) / (m - e)


def detect(assign, is_sil, k, mcs):
    if k == 0: return False
    groups = collections.defaultdict(list)
    for i, c in assign.items():
        groups[c].append(i)
    for c, mem in groups.items():
        if len(mem) < mcs: continue  # HDBSCAN would call it noise (idealized)
        s = sum(is_sil[i] for i in mem)
        if s >= 3 and s >= 0.5 * k and s >= 0.5 * len(mem):
            return True
    return False


KINDS = ["placement", "model_placement", "cell", "payload_short_final", "perfect", "perfect_by_placement",
         "perfect_by_arm", "perfect_by_cell", "silent_looks_clean", "oracle_presence"]
ARI_KINDS = ["perfect", "perfect_by_placement", "silent_looks_clean", "payload_short_final"]

for sname, (runs, grid) in SPLITS.items():
    S = [r for r in R if r["run"] in runs]
    sil = [r for r in S if r["label"] == "silent"]
    bg = [r for r in S if r["label"] != "silent"]
    supply = collections.Counter(r["cell"] for r in sil)
    weight = collections.Counter(r["cell"] for r in bg)
    print(f"\n######## {sname}: N background {len(bg)}, silent supply {len(sil)} in {len(supply)} cells")
    nb_no_supply = sum(v for c, v in weight.items() if c not in supply)
    print(f"background traces in cells with zero silent supply: {nb_no_supply}/{len(bg)}")
    print("supply cells (cell: silent supply / background):")
    for c in sorted(supply): print("   ", c, supply[c], "/", weight[c])
    rng = random.Random(0)
    print("k | prevalence | quota by placement (ih/to) | distinct draws | mean pairwise overlap")
    draws_by_k = {}
    for k in grid:
        q = quotas(k, supply, weight, rng)
        nd = 1
        for c in q: nd *= comb(supply[c], q[c])
        by = collections.Counter()
        for c, v in q.items(): by[c[3]] += v
        draws = []
        for d in range(DRAWS):
            rr = random.Random(f"{sname}|{k}|{d}")
            pick = []
            for c, v in q.items():
                pool = [r for r in sil if r["cell"] == c]
                pick += rr.sample(pool, v)
            draws.append(pick)
        draws_by_k[k] = draws
        ids = [set(r["id"] for r in d) for d in draws[:50]]
        ov = sum(len(a & b) for i, a in enumerate(ids) for b in ids[i + 1:]) / (len(ids) * (len(ids) - 1) / 2) / k
        print(f"  {k:3d} | {k/(len(bg)+k):5.1%} | {by.get('issue_hidden',0)}/{by.get('test_output',0)} | {nd} | {ov:.2f}")
    for mcs in (3, 5, 10):
        print(f"\n  min_cluster_size {mcs}: detection rate per k (real labels) and [within-cell permuted null]")
        print("  " + "clusterer".ljust(22) + " ".join(f"k={k:<11d}" for k in grid) + " MDC80")
        for kind in KINDS:
            line = []; mdc = None
            for k in grid:
                hit = 0; nhit = 0
                for d, pick in enumerate(draws_by_k[k]):
                    members = bg + pick
                    is_sil = {r["id"]: 0 for r in bg}
                    for r in pick: is_sil[r["id"]] = 1
                    A = clusters(members, kind)
                    hit += detect(A, is_sil, k, mcs)
                    # null: permute the silent flag within each cell of this draw, clusters fixed
                    rr = random.Random(f"{sname}|{k}|{d}|null")
                    bycell = collections.defaultdict(list)
                    for r in members: bycell[r["cell"]].append(r["id"])
                    perm = {}
                    for c, ids_ in bycell.items():
                        lab = [is_sil[i] for i in ids_]; rr.shuffle(lab)
                        perm.update(zip(ids_, lab))
                    nhit += detect(A, perm, k, mcs)
                rate, nrate = hit / DRAWS, nhit / DRAWS
                if mdc is None and rate >= 0.8: mdc = k
                line.append(f"{rate:4.2f}[{nrate:4.2f}]")
            print("  " + kind.ljust(22) + "  ".join(line) + f"  {mdc}")
    print("\n  Kill criterion 3 check, mcs 5, mean over draws: ARI(clusters, silent-vs-not) | ARI(clusters, placement)")
    print("  " + "clusterer".ljust(22) + " ".join(f"k={k:<13d}" for k in grid))
    for kind in ARI_KINDS:
        cells_ = []
        for k in grid:
            al = ap = 0.0
            for pick in draws_by_k[k]:
                members = bg + pick
                sil_ids = set(r["id"] for r in pick)
                A = clusters(members, kind)
                size = collections.Counter(A.values())
                lab = [A[r["id"]] if size[A[r["id"]]] >= 5 else "NOISE" for r in members]
                al += ari(lab, [r["id"] in sil_ids for r in members])
                ap += ari(lab, [r["placement"] for r in members])
            cells_.append(f"{al/DRAWS:5.2f}|{ap/DRAWS:5.2f}")
        print("  " + kind.ljust(22) + "  ".join(cells_))
