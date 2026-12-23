import json
import os
from torch.utils.data import DataLoader
from sentence_transformers import CrossEncoder, InputExample

def load_data(path):
    examples = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            examples.append(InputExample(texts=[row["query"], row["passage"]], label=float(row["label"])))
    return examples

def main():
    os.makedirs("checkpoints/erp_reranker", exist_ok=True)
    model = CrossEncoder("BAAI/bge-reranker-base", num_labels=1)

    train_samples = load_data("data/reranker_train.jsonl")
    train_dataloader = DataLoader(train_samples, shuffle=True, batch_size=4)

    model.fit(
        train_dataloader=train_dataloader,
        epochs=3,
        warmup_steps=10,
        output_path="checkpoints/erp_reranker"
    )
    model.save("checkpoints/erp_reranker")
    print("Đã train và lưu xong Reranker tại: checkpoints/erp_reranker")

if __name__ == "__main__":
    main()
