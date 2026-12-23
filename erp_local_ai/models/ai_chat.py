# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError

from ..services.rag_pipeline import (
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OLLAMA_URL,
    generate_answer_qwen25,
    retrieve_chunks,
)
from ..services.tv4_adapters import rerank_chunks, verify_claims


class AiChat(models.Model):
    _name = "ai.chat"
    _description = "AI RAG Chat"
    _order = "create_date desc, id desc"

    name = fields.Char(string="Tiêu đề", compute="_compute_name", store=True)
    question = fields.Text(string="Câu hỏi", required=True)
    collection_id = fields.Many2one(
        "ai.collection",
        string="Phạm vi bộ sưu tập",
        ondelete="set null",
        help="Để trống để tìm kiếm trên tất cả bộ sưu tập người dùng được phép đọc.",
    )
    top_k = fields.Integer(string="Số đoạn bằng chứng (Top-K)", default=5)
    answer = fields.Text(string="Câu trả lời", readonly=True)
    citations = fields.Text(string="Nguồn & Trích dẫn", readonly=True)
    verification_status = fields.Selection(
        [
            ("not_checked", "Chưa kiểm chứng"),
            ("pending_verifier", "Chờ AI-AI-02 kiểm chứng"),
            ("supported", "Được hỗ trợ"),
            ("partial", "Hỗ trợ một phần"),
            ("unsupported", "Chưa đủ bằng chứng"),
            ("abstained", "Từ chối trả lời"),
        ],
        string="Trạng thái kiểm chứng",
        default="not_checked",
        readonly=True,
    )
    verification_note = fields.Text(string="Chi tiết kiểm chứng", readonly=True)
    model_used = fields.Char(string="Model sử dụng", readonly=True)
    used_fallback = fields.Boolean(string="Dùng fallback bằng chứng", readonly=True)
    state = fields.Selection(
        [
            ("draft", "Mới tạo"),
            ("answered", "Đã trả lời"),
        ],
        string="Trạng thái",
        default="draft",
        readonly=True,
    )
    user_id = fields.Many2one(
        "res.users",
        string="Người hỏi",
        default=lambda self: self.env.user,
        readonly=True,
    )
    asked_at = fields.Datetime(string="Thời gian hỏi", readonly=True)

    @api.depends("question")
    def _compute_name(self):
        for rec in self:
            text = (rec.question or "").strip().replace("\n", " ")
            if not text:
                rec.name = "Câu hỏi mới"
            elif len(text) > 60:
                rec.name = text[:57] + "..."
            else:
                rec.name = text

    def _format_citations(self, chunks):
        if not chunks:
            return "Không có nguồn trích dẫn phù hợp."
        lines = []
        for idx, chunk in enumerate(chunks, start=1):
            doc_name = chunk.get("document_name") or "N/A"
            file_name = chunk.get("file_name") or ""
            source_label = (
                f"{doc_name} ({file_name})"
                if file_name and file_name != doc_name
                else doc_name
            )
            citation_key = chunk.get("citation_key") or "[unknown]"
            heading = chunk.get("heading") or "Tổng quan"
            score = float(chunk.get("rerank_score", chunk.get("retrieval_score", 0.0)))
            lines.append(
                f"{idx}. {citation_key} — {source_label} | Mục: {heading} (score={score:.3f})"
            )
        return "\n".join(lines)

    def action_ask(self):
        """Thực hiện luồng RAG local-only 4 bước tôn trọng Record Rule người dùng."""
        icp = self.env["ir.config_parameter"].sudo()
        ollama_url = icp.get_param("erp_local_ai.ollama_url", DEFAULT_OLLAMA_URL)
        ollama_model = icp.get_param("erp_local_ai.ollama_model", DEFAULT_OLLAMA_MODEL)

        for record in self:
            question = (record.question or "").strip()
            if not question:
                raise UserError("Vui lòng nhập câu hỏi trước khi thực hiện hỏi đáp.")

            top_k = max(1, min(record.top_k or 5, 20))

            # 1. Truy xuất ai.chunk đã indexed (không dùng sudo -> tôn trọng Record Rule)
            domain = [("document_state", "=", "indexed")]
            if record.collection_id:
                record.collection_id.check_access("read")
                domain.append(("collection_id", "=", record.collection_id.id))

            accessible_chunks = self.env["ai.chunk"].search(domain)
            candidate_chunks = retrieve_chunks(
                accessible_chunks,
                question,
                top_k=max(top_k * 2, 10),
            )

            # 2. Gọi rerank_chunks từ services/tv4_adapters.py (AI-AI-01)
            reranked_chunks = rerank_chunks(question, candidate_chunks, top_k=top_k)

            # 3. Gọi generate_answer_qwen25 từ services/rag_pipeline.py
            generation = generate_answer_qwen25(
                question,
                reranked_chunks,
                ollama_url=ollama_url,
                model_name=ollama_model,
            )

            # 4. Gọi verify_claims từ services/tv4_adapters.py (AI-AI-02)
            verification = verify_claims(
                question,
                generation["answer"],
                reranked_chunks,
                used_fallback=generation["used_fallback"],
            )

            record.write({
                "answer": generation["answer"],
                "citations": record._format_citations(reranked_chunks),
                "verification_status": verification["status"],
                "verification_note": verification["note"],
                "model_used": generation["model"],
                "used_fallback": generation["used_fallback"],
                "state": "answered",
                "asked_at": fields.Datetime.now(),
            })
        return True
