"""PRJ-AI-02: du doan tre tien do. Chay: python risk.py data.csv --data-end 2026-12-01 --t1 2026-07-01 --t2 2026-09-15"""
import argparse, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score, f1_score, brier_score_loss, precision_recall_curve

DEP = ["open_dependencies", "overdue_dependencies", "blocker_count"]
COST = ["planned_hours", "spent_hours", "spent_amount"]
BASE = ["progress", "days_left", "elapsed_ratio", "days_since_update"]
ALL = BASE + DEP + COST

def prepare(df, data_end, horizon):
    d = df.copy()
    for c in ["start_date", "cutoff_date", "baseline_due", "actual_finish"]:
        d[c] = pd.to_datetime(d[c])
    d["days_left"] = (d.baseline_due - d.cutoff_date).dt.days
    d["elapsed_ratio"] = (d.cutoff_date - d.start_date).dt.days / (d.baseline_due - d.start_date).dt.days.clip(lower=1)
    keep = ((d.days_left > 0) & (d.days_left <= horizon)          # han nam trong horizon
            & (d.baseline_due < pd.Timestamp(data_end))           # du thoi gian quan sat
            & (d.baseline_changed == 0)                           # doi baseline: loai, bao cao rieng
            & ~(d.actual_finish <= d.cutoff_date))                # da xong truoc cutoff
    d = d[keep].copy()
    end = pd.Timestamp(data_end)
    d["label"] = (d.actual_finish.isna() | (d.actual_finish > d.baseline_due) | (d.actual_finish > end)).astype(int)
    return d

def split(d, t1, t2):
    t1, t2 = pd.Timestamp(t1), pd.Timestamp(t2)
    tr = d[d.baseline_due < t1]                                   # nhan da biet truoc t1
    va = d[(d.cutoff_date >= t1) & (d.baseline_due < t2)]
    te = d[d.cutoff_date >= t2]
    va = va[~va.object_id.isin(tr.object_id)]                     # moi doi tuong chi o 1 tap
    te = te[~te.object_id.isin(pd.concat([tr, va]).object_id)]
    for name, part in [("train", tr), ("val", va), ("test", te)]:
        if part.label.nunique() < 2:
            raise SystemExit(f"{name}: thieu lop, can them du lieu hoac doi moc t1/t2")
    return tr, va, te

def rule(d):
    """Baseline 1: thoi gian troi qua vuot tien do."""
    return (d.elapsed_ratio - d.progress.fillna(0)).clip(0, 1).to_numpy()

def logreg(tr, cols):
    m = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                      LogisticRegression(max_iter=2000, random_state=42))
    m.fit(tr[cols], tr.label)
    return lambda d: m.predict_proba(d[cols])[:, 1]

def gbm(tr, va, cols, calibrate=True):
    m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15,
                           min_child_samples=20, random_state=42, verbose=-1)
    m.fit(tr[cols], tr.label)
    if not calibrate:
        return m, lambda d: m.predict_proba(d[cols])[:, 1]
    cal = LogisticRegression().fit(m.predict(va[cols], raw_score=True).reshape(-1, 1), va.label)
    m.cal_ = (float(cal.coef_[0, 0]), float(cal.intercept_[0]))
    return m, lambda d: cal.predict_proba(m.predict(d[cols], raw_score=True).reshape(-1, 1))[:, 1]

def best_threshold(y, p):
    pr, rc, th = precision_recall_curve(y, p)
    f = 2 * pr * rc / (pr + rc + 1e-9)
    return th[np.argmax(f[:-1])]

def evaluate(name, fn, va, te, n_boot=500):
    th, p, y = best_threshold(va.label, fn(va)), fn(te), te.label.to_numpy()
    rng = np.random.default_rng(42)
    groups = [np.flatnonzero(te.project_id.to_numpy() == g) for g in te.project_id.unique()]
    boot = []
    for _ in range(n_boot):                                       # bootstrap theo du an
        i = np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))])
        if len(set(y[i])) == 2:
            boot.append(average_precision_score(y[i], p[i]))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print(f"{name:22s} PR-AUC={average_precision_score(y, p):.3f} [{lo:.3f},{hi:.3f}] "
          f"F1={f1_score(y, p >= th):.3f} Brier={brier_score_loss(y, p):.3f}")

def explain(model, row, cols, top=3):
    """Dong gop cua feature vao diem tho (truoc calibration)."""
    c = model.predict(row[cols], pred_contrib=True)[0][:-1]
    return [(cols[i], round(float(c[i]), 3)) for i in np.argsort(-np.abs(c))[:top]]

def should_abstain(row):
    return bool(row[["progress", "days_since_update"]].isna().any(axis=None))

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("csv"); a.add_argument("--data-end", required=True)
    a.add_argument("--t1", required=True); a.add_argument("--t2", required=True)
    a.add_argument("--horizon", type=int, default=14)
    x = a.parse_args()
    tr, va, te = split(prepare(pd.read_csv(x.csv), x.data_end, x.horizon), x.t1, x.t2)
    print({"train": len(tr), "val": len(va), "test": len(te)})
    evaluate("baseline_rule", rule, va, te)
    evaluate("baseline_logreg", logreg(tr, ALL), va, te)
    model, full = gbm(tr, va, ALL)
    evaluate("lightgbm", full, va, te)
    evaluate("ablation_no_dependency", gbm(tr, va, BASE + COST)[1], va, te)
    evaluate("ablation_no_time_cost", gbm(tr, va, BASE + DEP)[1], va, te)
    evaluate("ablation_no_calibration", gbm(tr, va, ALL, False)[1], va, te)
    print("driver vi du:", explain(model, te.iloc[[0]], ALL))
    model.booster_.save_model("risk_model.txt")
    import json
    json.dump({"coef": model.cal_[0], "intercept": model.cal_[1], "horizon": x.horizon}, open("risk_cal.json", "w"))
