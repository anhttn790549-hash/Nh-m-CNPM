# -*- coding: utf-8 -*-
import base64
import hashlib

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from ..services.rag_pipeline import chunk_markdown


class AiDocument(models.Model):
    _name = "ai.document"
    _description = "AI Markdown Document"
    _order = "collection_id, name, id desc"

    name = fields.Char(string="Tên tài liệu", required=True)
    collection_id = fields.Many2one(
        "ai.collection",
        string="Bộ sưu tập",
        required=True,
        ondelete="cascade",
        index=True,
    )
    file_data = fields.Binary(string="File Markdown (.md)", attachment=True)
    file_name = fields.Char(string="Tên file")
    raw_content = fields.Text(string="Nội dung Markdown")
    content_hash = fields.Char(string="SHA-256 Hash", readonly=True, copy=False)
    version = fields.Char(string="Phiên bản", default="v1", required=True)
    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("queued", "Đang chờ index"),
            ("indexed", "Đã index"),
            ("error", "Lỗi"),
        ],
        string="Trạng thái",
        default="draft",
        required=True,
        readonly=True,
        copy=False,
        index=True,
    )
    chunk_ids = fields.One2many(
        "ai.chunk",
        "document_id",
        string="Các đoạn trích (Chunks)",
        readonly=True,
    )
    chunk_count = fields.Integer(string="Số chunk", compute="_compute_chunk_count")
    last_indexed_at = fields.Datetime(
        string="Index lần cuối",
        readonly=True,
        copy=False,
    )
    last_error = fields.Text(string="Lỗi gần nhất", readonly=True, copy=False)
    job_ids = fields.One2many(
        "ai.job",
        "document_id",
        string="Lịch sử Job",
        readonly=True,
    )

    @api.constrains("file_name")
    def _check_markdown_extension(self):
        for doc in self:
            if doc.file_name and not doc.file_name.strip().lower().endswith(".md"):
                raise ValidationError(
                    "Chỉ hỗ trợ tài liệu nguồn định dạng Markdown (.md)."
                )

    @api.depends("chunk_ids")
    def _compute_chunk_count(self):
        for doc in self:
            doc.chunk_count = len(doc.chunk_ids)

    def write(self, vals):
        content_fields = {"file_data", "raw_content", "file_name", "version"}
        should_reset = (
            not self.env.context.get("skip_reset_state")
            and "state" not in vals
            and bool(content_fields.intersection(vals.keys()))
        )
        res = super().write(vals)
        if should_reset:
            indexed_docs = self.filtered(lambda d: d.state == "indexed")
            if indexed_docs:
                indexed_docs.with_context(skip_reset_state=True).write({
                    "state": "draft",
                    "last_error": False,
                })
        return res

    def _get_version_tag(self):
        self.ensure_one()
        raw_version = (self.version or "1").strip()
        if raw_version.lower().startswith("v") and len(raw_version) > 1:
            return f"v{raw_version[1:]}"
        return f"v{raw_version}"

    def _get_citation_doc_label(self):
        self.ensure_one()
        label = (self.name or self.file_name or f"doc_{self.id}").strip()
        return label.replace("[", "(").replace("]", ")")

    def _extract_markdown_text(self):
        self.ensure_one()
        if self.raw_content and self.raw_content.strip():
            return self.raw_content
        if self.file_data:
            raw_bytes = base64.b64decode(self.file_data)
            return raw_bytes.decode("utf-8-sig", errors="replace")
        return ""

    def action_queue_index(self):
        if not self.env.user.has_group("erp_local_ai.group_ai_manager"):
            raise AccessError(
                "Chỉ Quản lý AI (group_ai_manager) mới được đưa tài liệu vào hàng đợi index."
            )

        job_model = self.env["ai.job"]
        for doc in self:
            if not (doc.raw_content and doc.raw_content.strip()) and not doc.file_data:
                raise UserError(
                    f"Tài liệu '{doc.name}' chưa có nội dung Markdown hoặc file .md đính kèm."
                )

            existing_job = job_model.search(
                [
                    ("document_id", "=", doc.id),
                    ("job_type", "=", "index_doc"),
                    ("state", "in", ("pending", "running")),
                ],
                limit=1,
            )
            if not existing_job:
                job_model.create({
                    "job_type": "index_doc",
                    "document_id": doc.id,
                    "target_version": doc.version,
                    "requested_by_id": self.env.user.id,
                    "state": "pending",
                })

            doc.with_context(skip_reset_state=True).write({
                "state": "queued",
                "last_error": False,
            })
        return True

    def _process_indexing(self):
        """Đọc `.md`, cắt chunk theo `#`, `##`, `###` và lưu `ai.chunk` kèm `citation_key`."""
        self.ensure_one()
        markdown_text = self._extract_markdown_text()
        if not markdown_text or not markdown_text.strip():
            raise ValueError(
                f"Tài liệu '{self.name}' không có nội dung Markdown hợp lệ để index."
            )

        parsed_chunks = chunk_markdown(markdown_text)
        if not parsed_chunks:
            raise ValueError(
                f"Không thể tách chunk từ nội dung tài liệu '{self.name}'."
            )

        doc_label = self._get_citation_doc_label()
        version_tag = self._get_version_tag()
        content_hash = hashlib.sha256(markdown_text.encode("utf-8")).hexdigest()

        self.chunk_ids.unlink()
        chunk_vals = [
            {
                "document_id": self.id,
                "chunk_index": idx,
                "heading": item["heading"],
                "content": item["content"],
                "citation_key": f"[{doc_label}:{version_tag}#C{idx}]",
            }
            for idx, item in enumerate(parsed_chunks, start=1)
        ]
        self.env["ai.chunk"].create(chunk_vals)

        write_vals = {
            "state": "indexed",
            "content_hash": content_hash,
            "last_indexed_at": fields.Datetime.now(),
            "last_error": False,
        }
        if not (self.raw_content and self.raw_content.strip()):
            write_vals["raw_content"] = markdown_text
        self.with_context(skip_reset_state=True).write(write_vals)
        return len(chunk_vals)

    def action_view_chunks(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": f"Chunks - {self.name}",
            "res_model": "ai.chunk",
            "view_mode": "list,form",
            "domain": [("document_id", "=", self.id)],
            "context": {"create": False},
        }


class AiChunk(models.Model):
    _name = "ai.chunk"
    _description = "AI Document Chunk"
    _order = "document_id, chunk_index"
    _rec_name = "citation_key"

    document_id = fields.Many2one(
        "ai.document",
        string="Tài liệu",
        required=True,
        ondelete="cascade",
        index=True,
    )
    collection_id = fields.Many2one(
        "ai.collection",
        string="Bộ sưu tập",
        related="document_id.collection_id",
        store=True,
        index=True,
        readonly=True,
    )
    document_state = fields.Selection(
        related="document_id.state",
        string="Trạng thái tài liệu",
        store=True,
        index=True,
        readonly=True,
    )
    document_version = fields.Char(
        related="document_id.version",
        string="Phiên bản tài liệu",
        readonly=True,
    )
    chunk_index = fields.Integer(string="Thứ tự chunk", required=True)
    heading = fields.Char(string="Tiêu đề mục", default="Tổng quan")
    content = fields.Text(string="Nội dung chunk", required=True)
    citation_key = fields.Char(string="Mã trích dẫn", required=True, index=True)
    token_estimate = fields.Integer(
        string="Số từ ước lượng",
        compute="_compute_token_estimate",
        store=True,
    )

    _document_chunk_unique = models.Constraint(
        "UNIQUE(document_id, chunk_index)",
        "Thứ tự chunk phải là duy nhất trong mỗi tài liệu!",
    )

    @api.depends("content")
    def _compute_token_estimate(self):
        for chunk in self:
            chunk.token_estimate = len((chunk.content or "").split())
