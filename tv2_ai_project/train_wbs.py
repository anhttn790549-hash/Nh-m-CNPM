"""LoRA cho Qwen2.5. CHUA CHAY THU. Can GPU va model tai san ve may.
python train_wbs.py --model /models/Qwen2.5-1.5B-Instruct --train train.jsonl --val val.jsonl
Moi dong jsonl: {"brief": {...}, "wbs": {...}}"""
import argparse, json, torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments, set_seed

from wbs_common import SYS
a = argparse.ArgumentParser()
for f in ["--model", "--train", "--val"]: a.add_argument(f, required=True)
a.add_argument("--no-sources", action="store_true")  # ablation
x = a.parse_args(); set_seed(42)
tok = AutoTokenizer.from_pretrained(x.model, local_files_only=True)

def encode(r):
    if x.no_sources:
        r = {**r, "wbs": {**r["wbs"], "nodes": [{**n, "source_spans": []} for n in r["wbs"]["nodes"]]}}
    msgs = [{"role": "system", "content": SYS},
            {"role": "user", "content": json.dumps(r["brief"], ensure_ascii=False)}]
    prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    p = tok(prompt, add_special_tokens=False).input_ids
    t = tok(json.dumps(r["wbs"], ensure_ascii=False) + tok.eos_token, add_special_tokens=False).input_ids
    if len(p) + len(t) > 4096: raise ValueError("mau qua dai, khong tu cat")
    return {"input_ids": p + t, "labels": [-100] * len(p) + t}

def load(path):
    return Dataset.from_list([encode(json.loads(l)) for l in open(path, encoding="utf-8")])

def collate(batch):
    n = max(len(b["input_ids"]) for b in batch)
    pad = lambda k, v: torch.tensor([b[k] + [v] * (n - len(b[k])) for b in batch])
    ids = pad("input_ids", tok.pad_token_id)
    mask = torch.tensor([[1] * len(b["input_ids"]) + [0] * (n - len(b["input_ids"])) for b in batch])
    return {"input_ids": ids, "labels": pad("labels", -100), "attention_mask": mask}

model = get_peft_model(AutoModelForCausalLM.from_pretrained(x.model, local_files_only=True),
    LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
               target_modules=["q_proj", "k_proj", "v_proj", "o_proj"]))
out = "wbs_lora_nosrc" if x.no_sources else "wbs_lora"
tr = Trainer(model=model, data_collator=collate, train_dataset=load(x.train), eval_dataset=load(x.val),
    args=TrainingArguments(out, num_train_epochs=5, per_device_train_batch_size=1,
        gradient_accumulation_steps=8, learning_rate=2e-4, eval_strategy="epoch",
        save_strategy="epoch", load_best_model_at_end=True, logging_steps=10, seed=42, report_to="none"))
tr.train(); model.save_pretrained(out + "/best")
