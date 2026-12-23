import torch
from sentence_transformers import CrossEncoder
from transformers import AutoTokenizer, AutoModelForSequenceClassification

LABEL_MAP = {
    0: "REFUTED",          # Nguồn mâu thuẫn / citation sai
    1: "NOT_ENOUGH_INFO",  # Thiếu chứng cứ
    2: "SUPPORTED"         # Đúng với nguồn
}

class ERPModelService:
    def __init__(self, reranker_dir="checkpoints/erp_reranker", verifier_dir="checkpoints/erp_verifier"):
        self.reranker = CrossEncoder(reranker_dir)
        self.tokenizer = AutoTokenizer.from_pretrained(verifier_dir)
        self.verifier = AutoModelForSequenceClassification.from_pretrained(verifier_dir)
        self.verifier.eval()

    def rerank(self, query: str, passages: list[str], top_k: int = 3):
        """Xếp hạng lại các đoạn văn bản chứng cứ theo độ liên quan."""
        if not passages:
            return []
        pairs = [[query, p] for p in passages]
        scores = self.reranker.predict(pairs)
        ranked = sorted(
            [{"passage": p, "score": float(s)} for p, s in zip(passages, scores)],
            key=lambda x: x["score"],
            reverse=True
        )
        return ranked[:top_k]

    def verify(self, claim: str, evidence: str):
        """Kiểm chứng một câu khẳng định (claim) so với chứng cứ (evidence)."""
        inputs = self.tokenizer(claim, evidence, return_tensors="pt", truncation=True, max_length=256)
        with torch.no_grad():
            probs = torch.softmax(self.verifier(**inputs).logits, dim=-1)[0]
        pred_id = int(torch.argmax(probs).item())
        return {
            "label": LABEL_MAP[pred_id],
            "confidence": float(probs[pred_id].item())
        }

# Chạy test nhanh 3 ca biên (mâu thuẫn, thiếu chứng cứ, citation sai)
if __name__ == "__main__":
    service = ERPModelService()
    tests = [
        ("Mâu thuẫn", "Đơn nghỉ phép phải do giám đốc ký tay.", "Trưởng bộ phận duyệt đơn nghỉ phép trực tuyến trên Odoo."),
        ("Thiếu chứng cứ", "Nhân viên được nghỉ 12 ngày/năm.", "Thời gian làm việc từ thứ 2 đến thứ 6."),
        ("Citation sai", "Hệ thống dùng PostgreSQL 15.", "Cấu hình máy in hóa đơn POS qua cổng USB.")
    ]
    for name, claim, evidence in tests:
        print(f"[{name}] ->", service.verify(claim, evidence))
