"""python wbs_eval.py test.jsonl pred.jsonl  (nguong dat: xem chuan AI cua de)"""
import json, sys
import numpy as np
from wbs import validate, node_f1
gold = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
pred = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8")]
assert len(gold) == len(pred), "so dong khong khop"
valid, f1 = [], []
for g, p in zip(gold, pred):
    ok = not validate(g["brief"], p)
    valid.append(ok); f1.append(node_f1(g["wbs"], p) if ok else 0.0)
rng = np.random.default_rng(42)
for name, v in [("hop_le", valid), ("node_f1", f1)]:
    v = np.array(v, dtype=float)
    boot = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(1000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print(f"{name}: {v.mean():.3f} [{lo:.3f}, {hi:.3f}] n={len(v)}")
