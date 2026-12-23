import json
import os
import torch
from torch.utils.data import Dataset
from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments

MODEL_NAME = "xlm-roberta-base"

class VerifierDataset(Dataset):
    def __init__(self, path, tokenizer, max_len=256):
        self.rows = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                self.rows.append(json.loads(line))
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        row = self.rows[idx]
        enc = self.tokenizer(
            row["claim"],
            row["evidence"],
            truncation=True,
            padding="max_length",
            max_length=self.max_len,
            return_tensors="pt"
        )
        item = {k: v.squeeze(0) for k, v in enc.items()}
        item["labels"] = torch.tensor(int(row["label"]), dtype=torch.long)
        return item

def main():
    os.makedirs("checkpoints/erp_verifier", exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=3)

    train_ds = VerifierDataset("data/verifier_train.jsonl", tokenizer)
    val_ds = VerifierDataset("data/verifier_val.jsonl", tokenizer)

    args = TrainingArguments(
        output_dir="checkpoints/erp_verifier",
        num_train_epochs=3,
        per_device_train_batch_size=4,
        per_device_eval_batch_size=4,
        logging_steps=5,
        save_strategy="no",
        report_to="none"
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=val_ds
    )
    trainer.train()
    model.save_pretrained("checkpoints/erp_verifier")
    tokenizer.save_pretrained("checkpoints/erp_verifier")
    print("Đã train và lưu xong Claim Verifier tại: checkpoints/erp_verifier")

if __name__ == "__main__":
    main()
