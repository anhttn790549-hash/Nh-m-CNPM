import json
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, classification_report
from sentence_transformers import CrossEncoder
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch

def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f]

def eval_reranker(model_path, val_path="data/reranker_val.jsonl", k=3):
    model = CrossEncoder(model_path)
    data = load_jsonl(val_path)
    groups = {}
    for row in data:
        groups.setdefault(row["query"], []).append(row)

    mrr_list, recall_list = [], []
    for query, items in groups.items():
        pairs = [[query, x["passage"]] for x in items]
        scores = model.predict(pairs)
        ranked = [x for _, x in sorted(zip(scores, items), key=lambda p: p[0], reverse=True)]
        rr = 0.0
        for idx, item in enumerate(ranked, start=1):
            if item["label"] == 1:
                rr = 1.0 / idx
                break
        mrr_list.append(rr)
        top_k_hits = any(x["label"] == 1 for x in ranked[:k])
        recall_list.append(1.0 if top_k_hits else 0.0)

    print(f"=== RERANKER ({model_path}) ===")
    print(f"MRR: {np.mean(mrr_list):.4f} | Recall@{k}: {np.mean(recall_list):.4f}\n")

def eval_verifier(model_path, val_path="data/verifier_val.jsonl"):
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForSequenceClassification.from_pretrained(model_path)
    model.eval()
    data = load_jsonl(val_path)
    y_true, y_pred = [], []
    for row in data:
        inputs = tokenizer(row["claim"], row["evidence"], return_tensors="pt", truncation=True, max_length=256)
        with torch.no_grad():
            logits = model(**inputs).logits
        pred = int(torch.argmax(logits, dim=-1).item())
        y_true.append(row["label"])
        y_pred.append(pred)

    acc = accuracy_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred, average="macro")
    print(f"=== CLAIM VERIFIER ({model_path}) ===")
    print(f"Accuracy: {acc:.4f} | Macro-F1: {f1:.4f}")
    print(classification_report(y_true, y_pred, target_names=["REFUTED", "NOT_ENOUGH_INFO", "SUPPORTED"], zero_division=0))

if __name__ == "__main__":
    eval_reranker("BAAI/bge-reranker-base")
    eval_reranker("checkpoints/erp_reranker")
    eval_verifier("xlm-roberta-base")
    eval_verifier("checkpoints/erp_verifier")
