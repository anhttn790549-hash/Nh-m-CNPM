"""API noi bo cho Odoo. POST /wbs {"brief":..}  POST /risk {"row":..}
AI_TOKEN=xxx python server.py --model /models/qwen --adapter wbs_lora/best"""
import argparse, hashlib, hmac, json, os
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from wbs import validate

def digest(o): return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()

def risk(row):
    import numpy as np, pandas as pd, lightgbm as lgb
    from risk import ALL
    if row.get("progress") is None or row.get("days_since_update") is None:
        return {"abstained": True, "reason": "thieu du lieu tien do"}
    cal = json.load(open("risk_cal.json"))
    start, cut, due = (date.fromisoformat(row[k]) for k in ["start_date", "cutoff_date", "baseline_due"])
    left = (due - cut).days
    if not 0 < left <= cal["horizon"]:
        return {"abstained": True, "reason": "ngoai horizon"}
    r = {**row, "days_left": left, "elapsed_ratio": (cut - start).days / max((due - start).days, 1)}
    X = pd.DataFrame([r])[ALL].astype(float)
    m = lgb.Booster(model_file="risk_model.txt")
    p = 1 / (1 + np.exp(-(cal["coef"] * m.predict(X, raw_score=True)[0] + cal["intercept"])))
    c = m.predict(X, pred_contrib=True)[0][:-1]
    return {"abstained": False, "p_late": float(p), "model_version": digest(m.model_to_string())[:12],
            "drivers": [ALL[i] for i in np.argsort(-np.abs(c))[:3]]}

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--model"); a.add_argument("--adapter")
    a.add_argument("--host", default="127.0.0.1"); a.add_argument("--port", type=int, default=8008)
    x = a.parse_args()
    token = os.environ["AI_TOKEN"]
    from wbs_infer import LLM, template
    gen = LLM(x.model, x.adapter) if x.model else template
    version = x.adapter or x.model or "template-baseline"
    lock = Lock()

    class H(BaseHTTPRequestHandler):
        def reply(self, code, body):
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json")
            self.end_headers(); self.wfile.write(data)
        def do_POST(self):
            if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {token}".encode()):
                return self.reply(401, {"error": "unauthorized"})
            try:
                req = json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 1_000_000)))
                with lock:
                    if self.path == "/wbs":
                        out = gen(req["brief"]); errs = validate(req["brief"], out)
                        res = {"abstained": bool(errs or out.get("abstain")), "errors": errs,
                               "proposal": None if errs else out, "model_version": version}
                    elif self.path == "/risk":
                        res = risk(req["row"])
                    else:
                        return self.reply(404, {"error": "not found"})
                self.reply(200, {**res, "input_snapshot": digest(req)})
            except Exception as e:
                self.reply(400, {"error": type(e).__name__})
    ThreadingHTTPServer((x.host, x.port), H).serve_forever()

if __name__ == "__main__":
    main()
