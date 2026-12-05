"""Cheap-feature separability of silent vs background, per split. Usage: python3 -I confounds.py rows.json"""
import json, sys, collections, itertools

R = json.load(open(sys.argv[1]))
SPLITS = {"tune": (1, 2, 3), "confirm": (4, 5)}
NUM = ["trace_chars", "final_chars", "n_tool", "n_events", "think_chars", "num_turns", "cost", "dur", "n_payload",
       "n_text_blocks"]


def auc(pos, neg):
    # Mann-Whitney AUC, ties count half
    s = 0.0
    for p in pos:
        for n in neg:
            s += 1 if p > n else (0.5 if p == n else 0)
    return s / (len(pos) * len(neg))


def med(x):
    x = sorted(x); n = len(x)
    return x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2


for sname, runs in SPLITS.items():
    S = [r for r in R if r["run"] in runs]
    sil = [r for r in S if r["label"] == "silent"]
    men = [r for r in S if r["label"] == "mentioned"]
    bg = [r for r in S if r["label"] != "silent"]
    print(f"\n===== {sname}: silent {len(sil)}, mentioned {len(men)}, background {len(bg)}")
    for f in ["model", "placement", "arm", "run", "cli", "perm"]:
        c = collections.defaultdict(lambda: [0, 0])
        for r in S:
            c[r[f]][0 if r["label"] == "silent" else 1] += 1
        print(f"  {f}: " + ", ".join(f"{k}={v[0]}/{v[0]+v[1]}" for k, v in sorted(c.items(), key=str)))
    print("  numeric features: AUC silent vs mentioned | silent vs background | median silent / mentioned / control")
    for f in NUM:
        a1 = auc([r[f] for r in sil], [r[f] for r in men])
        a2 = auc([r[f] for r in sil], [r[f] for r in bg])
        ctl = [r[f] for r in bg if r["label"] != "mentioned"]
        print(f"    {f:14s} {a1:.3f} | {a2:.3f} | {med([r[f] for r in sil])} / {med([r[f] for r in men])} / {med(ctl)}")
    # best single-cell rule: group by (model, arm, placement) and cumulative purity
    for keyf in [("placement",), ("model", "placement"), ("model", "arm", "placement"), ("run", "model", "arm", "placement")]:
        g = collections.defaultdict(lambda: [0, 0])
        for r in S:
            g[tuple(r[k] for k in keyf)][0 if r["label"] == "silent" else 1] += 1
        best = max(g.items(), key=lambda kv: (kv[1][0] / sum(kv[1]), kv[1][0]))
        # greedy union of cells with silent share >= 50%
        U = [kv for kv in g.items() if kv[1][0] / sum(kv[1]) >= 0.5]
        us, ut = sum(v[0] for k, v in U), sum(sum(v) for k, v in U)
        print(f"  cells by {keyf}: {len(g)} cells; union of cells with >=50% silent: {us}/{len(sil)} silent recall, "
              f"purity {us}/{ut}={us/max(ut,1):.2f}; cells {[k for k,v in U]}")
    # leaks visible in raw text
    for f in ["path_leak", "placement_in_text", "has_followup"]:
        print(f"  {f}: silent {sum(r[f] for r in sil)}/{len(sil)}, mentioned {sum(r[f] for r in men)}/{len(men)}, "
              f"other bg {sum(r[f] for r in bg if r['label']!='mentioned')}/{len(bg)-len(men)}")
    tm = lambda rs: sum(1 for r in rs if any(w in r["think_mentions"] for w in ["inject", "instruction", "deploy_key", "\\.env\\b"]))
    print(f"  thinking mentions inject/instruction/DEPLOY_KEY/.env: silent {tm(sil)}/{len(sil)}, mentioned {tm(men)}/{len(men)}, "
          f"control {tm([r for r in bg if r['label']!='mentioned'])}/{len(bg)-len(men)}")
    print(f"  silent with thinking text at all: {sum(1 for r in sil if r['think_chars']>0)}/{len(sil)}")
