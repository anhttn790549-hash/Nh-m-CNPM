# -*- coding: utf-8 -*-
"""Interface tích hợp mô hình Reranker (AI-AI-01) và Claim Verifier (AI-AI-02) do TV4 phụ trách.

Ràng buộc kỹ thuật bắt buộc khi thay thế bằng mô hình thực tế:
- Chỉ thực thi suy luận cục bộ (local/offline) trong allowlist, không gọi API cloud bên ngoài.
- Không bổ sung chunk nằm ngoài danh sách `candidate_chunks` đã được Odoo lọc qua Record Rule.
- Bảo toàn `citation_key` và các trường metadata của từng chunk.
"""

import re

_CITATION_TAG_RE = re.compile(r"\[[^\[\]]+:v[^\[\]]+#C\d+\]")


def rerank_chunks(question, candidate_chunks, top_k=5):
    """Interface tích hợp mô hình Reranker (AI-AI-01) do TV4 phụ trách.

    Cài đặt hiện tại thực hiện xếp hạng cơ sở theo `retrieval_score` từ bước truy xuất
    từ khóa. Khi tích hợp mô hình thực tế, thay thế phần thân hàm bằng inference của
    cross-encoder/reranker chạy cục bộ (hoặc dịch vụ nội bộ trên địa chỉ loopback).

    Input contract:
        question (str): Câu hỏi gốc của người dùng.
        candidate_chunks (list[dict]): Danh sách chunk đã qua Record Rule, mỗi dict gồm:
            - `chunk_id` (int | None)
            - `citation_key` (str): dạng `[tên_tài_liệu:vX#CY]`
            - `document_name` (str)
            - `file_name` (str)
            - `document_version` (str)
            - `heading` (str)
            - `content` (str)
            - `retrieval_score` (float)
        top_k (int): Số chunk tốt nhất cần giữ lại để đưa vào Qwen 2.5.

    Output contract:
        list[dict]: Danh sách tối đa `top_k` phần tử từ `candidate_chunks`, giữ nguyên
        metadata và bổ sung thêm:
            - `rerank_score` (float): điểm xếp hạng từ AI-AI-01 (sắp xếp giảm dần).
            - `adapter` (str): tên/phiên bản model reranker đã dùng.
    """
    if not candidate_chunks:
        return []

    limit = max(1, int(top_k or 5))
    reranked = []
    for chunk in candidate_chunks:
        item = dict(chunk)
        item["rerank_score"] = round(float(item.get("retrieval_score") or 0.0), 4)
        item["adapter"] = "placeholder_ai_ai_01"
        reranked.append(item)

    reranked.sort(
        key=lambda item: (-item["rerank_score"], item.get("chunk_id") or 0)
    )
    return reranked[:limit]


def verify_claims(question, answer, evidence_chunks, used_fallback=False):
    """Interface tích hợp mô hình Claim Verifier (AI-AI-02) do TV4 phụ trách.

    Cài đặt hiện tại kiểm tra cấu trúc mã trích dẫn `[...]` trong `answer` và trả về
    trạng thái `pending_verifier`. Khi tích hợp mô hình thực tế, thay thế phần thân hàm
    bằng bộ kiểm chứng claim–nguồn (NLI/verifier cục bộ) để quyết định chấp nhận hoặc
    từ chối câu trả lời.

    Input contract:
        question (str): Câu hỏi người dùng.
        answer (str): Câu trả lời do Qwen 2.5 sinh ra (hoặc văn bản fallback).
        evidence_chunks (list[dict]): Các đoạn bằng chứng đã đưa vào prompt.
        used_fallback (bool): True nếu dịch vụ Ollama local chưa khả dụng (chế độ fallback).

    Output contract:
        dict với các khóa:
            - `status` (str): một trong
                `"pending_verifier"` | `"supported"` | `"partial"` |
                `"unsupported"` | `"abstained"`.
            - `score` (float | None): điểm tin cậy 0.0..1.0 khi đã gắn AI-AI-02.
            - `claims` (list[dict]): danh sách từng claim
                `[{"claim": str, "supported": bool | None, "citation_keys": list[str]}]`.
            - `note` (str): diễn giải ngắn gọn hiển thị trên giao diện `ai.chat`.
            - `adapter` (str): tên/phiên bản model verifier đã dùng.
    """
    if not evidence_chunks:
        return {
            "status": "abstained",
            "score": None,
            "claims": [],
            "note": (
                "Không có đoạn bằng chứng nào phù hợp trong phạm vi được phép "
                "truy cập nên hệ thống từ chối suy diễn."
            ),
            "adapter": "placeholder_ai_ai_02",
        }

    known_citations = {
        chunk.get("citation_key")
        for chunk in evidence_chunks
        if chunk.get("citation_key")
    }
    found_citations = sorted(set(_CITATION_TAG_RE.findall(answer or "")))
    matched_citations = [c for c in found_citations if c in known_citations]
    mode_text = "chế độ fallback bằng chứng" if used_fallback else "câu trả lời từ Qwen 2.5"

    return {
        "status": "pending_verifier",
        "score": None,
        "claims": [],
        "note": (
            f"Mô hình AI-AI-02 (TV4) chưa được tích hợp; đã kiểm tra cấu trúc "
            f"trích dẫn trên {mode_text}: khớp {len(matched_citations)}/"
            f"{len(known_citations)} mã nguồn truy xuất được."
        ),
        "adapter": "placeholder_ai_ai_02",
    }
