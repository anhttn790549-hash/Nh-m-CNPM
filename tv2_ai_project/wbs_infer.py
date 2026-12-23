"""Baseline template, baseline model chua fine-tune, model LoRA.
python wbs_infer.py --mode template --data test.jsonl --out pred.jsonl
python wbs_infer.py --mode base --model /models/qwen --data test.jsonl --out pred.jsonl
python wbs_infer.py --mode lora --model /models/qwen --adapter wbs_lora/best --data test.jsonl --out pred.jsonl
Them --no-constraint de lam ablation."""
import argparse, json

def template(brief):
    nodes = []
    for s in brief["spans"]:
        if not s.get("is_deliverable"): continue
        prev = []
        for step, hours in [("Phan tich", 4), ("Thuc hien", 16), ("Kiem thu", 6), ("Ban giao", 0)]:
            i = f"T{len(nodes) + 1}"
            nodes.append({"id": i, "parent_id": None, "type": "milestone" if step == "Ban giao" else "task",
                          "name": f"{step}: {s['text']}", "effort_hours": hours,
                          "depends_on": prev, "source_spans": [s["id"]]})
            prev = [i]
    return {"abstain": not nodes, "missing_info": [] if nodes else ["thieu deliverable"], "nodes": nodes}

class LLM:
    def __init__(self, path, adapter=None, constrained=True):
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.m = AutoModelForCausalLM.from_pretrained(path, local_files_only=True, device_map="auto")
        if adapter:
            from peft import PeftModel
            self.m = PeftModel.from_pretrained(self.m, adapter)
        self.m.eval()
        self.fn = None
        if constrained:
            from lmformatenforcer import JsonSchemaParser
            from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn
            from wbs_common import SCHEMA
            self.fn = build_transformers_prefix_allowed_tokens_fn(self.tok, JsonSchemaParser(SCHEMA))

    def __call__(self, brief):
        from wbs_common import SYS
        msgs = [{"role": "system", "content": SYS},
                {"role": "user", "content": json.dumps(brief, ensure_ascii=False)}]
        text = self.tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        x = self.tok(text, return_tensors="pt", add_special_tokens=False).to(self.m.device)
        y = self.m.generate(**x, max_new_tokens=2048, do_sample=False, prefix_allowed_tokens_fn=self.fn)
        out = self.tok.decode(y[0][x.input_ids.shape[1]:], skip_special_tokens=True)
        try: return json.loads(out)
        except json.JSONDecodeError: return {"error": "JSON hong", "raw": out}

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--mode", choices=["template", "base", "lora"], required=True)
    for f in ["--data", "--out"]: a.add_argument(f, required=True)
    a.add_argument("--model"); a.add_argument("--adapter")
    a.add_argument("--no-constraint", action="store_true")
    x = a.parse_args()
    if x.mode == "lora" and not x.adapter: a.error("lora can --adapter")
    gen = template if x.mode == "template" else LLM(x.model, x.adapter if x.mode == "lora" else None, not x.no_constraint)
    with open(x.out, "w", encoding="utf-8") as f:
        for line in open(x.data, encoding="utf-8"):
            f.write(json.dumps(gen(json.loads(line)["brief"]), ensure_ascii=False) + "\n")
