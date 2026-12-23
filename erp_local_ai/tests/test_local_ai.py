# -*- coding: utf-8 -*-
import base64
import json
import urllib.error
from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase, tagged
from odoo.tools import mute_logger

from ..services import rag_pipeline
from ..services.rag_pipeline import generate_answer_qwen25


class _MockOllamaResponse:
    """Context manager giả lập HTTP response từ Ollama local."""

    def __init__(self, payload):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


@tagged("post_install", "-at_install", "erp_local_ai")
class TestErpLocalAi(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group_internal = cls.env.ref("base.group_user")
        cls.group_ai_user = cls.env.ref("erp_local_ai.group_ai_user")
        cls.group_ai_manager = cls.env.ref("erp_local_ai.group_ai_manager")
        cls.group_project_manager = cls.env.ref("project.group_project_manager")

        users_model = cls.env["res.users"].with_context(no_reset_password=True)
        cls.manager_user = users_model.create({
            "name": "AI Manager Test",
            "login": "ai_manager_test",
            "email": "ai_manager_test@example.local",
            "group_ids": [Command.set([
                cls.group_internal.id,
                cls.group_ai_manager.id,
            ])],
        })
        cls.basic_user = users_model.create({
            "name": "AI Basic User Test",
            "login": "ai_basic_user_test",
            "email": "ai_basic_user_test@example.local",
            "group_ids": [Command.set([
                cls.group_internal.id,
                cls.group_ai_user.id,
            ])],
        })

    def test_01_queue_cron_chunking_and_indexed_state(self):
        """Luồng 1: Queue tài liệu .md -> chạy cron -> kiểm tra chunking & state=indexed."""
        collection = self.env["ai.collection"].with_user(self.manager_user).create({
            "name": "Tài liệu kỹ thuật",
            "code": "TECH-DOCS",
            "version": "1.0",
            "allowed_group_ids": [Command.set([self.group_ai_user.id])],
        })

        markdown_sample = (
            "# Kiến trúc hệ thống\n"
            "Hệ thống chạy hoàn toàn local trên Odoo 19 và PostgreSQL.\n\n"
            "## Pipeline RAG\n"
            "Cắt chunk theo tiêu đề Markdown và gọi Ollama Qwen 2.5.\n\n"
            "```python\n"
            "# Comment trong code block không được tạo chunk mới\n"
            "model = 'qwen2.5:3b'\n"
            "```\n\n"
            "### Trích dẫn nguồn\n"
            "Mỗi đoạn đều có mã citation_key chuẩn.\n"
        )
        doc_raw = self.env["ai.document"].with_user(self.manager_user).create({
            "name": "REQUIREMENTS.md",
            "file_name": "REQUIREMENTS.md",
            "collection_id": collection.id,
            "version": "v1",
            "raw_content": markdown_sample,
        })

        encoded_md = base64.b64encode(
            "# Hướng dẫn tùy biến\nDùng thẻ list thay cho tree trong Odoo 19.\n".encode("utf-8")
        )
        doc_file = self.env["ai.document"].with_user(self.manager_user).create({
            "name": "CUSTOMIZATION.md",
            "file_name": "CUSTOMIZATION.md",
            "collection_id": collection.id,
            "version": "2",
            "file_data": encoded_md,
        })

        # Đưa vào queue và kiểm tra idempotency khi bấm queue lặp lại
        doc_raw.with_user(self.manager_user).action_queue_index()
        doc_raw.with_user(self.manager_user).action_queue_index()
        doc_file.with_user(self.manager_user).action_queue_index()

        self.assertEqual(doc_raw.state, "queued")
        self.assertEqual(doc_file.state, "queued")
        pending_jobs = self.env["ai.job"].with_user(self.manager_user).search([
            ("document_id", "in", [doc_raw.id, doc_file.id]),
            ("state", "=", "pending"),
        ])
        self.assertEqual(len(pending_jobs), 2)

        # Chạy cron xử lý hàng đợi (dưới quyền manager/cron, không cần sudo)
        processed = self.env["ai.job"].with_user(self.manager_user).cron_process_pending_jobs()
        self.assertGreaterEqual(processed, 2)

        doc_raw.invalidate_recordset()
        doc_file.invalidate_recordset()
        self.assertEqual(doc_raw.state, "indexed")
        self.assertEqual(doc_file.state, "indexed")
        self.assertTrue(doc_raw.content_hash)

        # Có đúng 3 heading thực (#, ##, ###); comment '#' trong code block bị bỏ qua
        self.assertEqual(len(doc_raw.chunk_ids), 3)
        self.assertEqual(
            doc_raw.chunk_ids.mapped("citation_key"),
            [
                "[REQUIREMENTS.md:v1#C1]",
                "[REQUIREMENTS.md:v1#C2]",
                "[REQUIREMENTS.md:v1#C3]",
            ],
        )
        self.assertEqual(len(doc_file.chunk_ids), 1)
        self.assertEqual(doc_file.chunk_ids.citation_key, "[CUSTOMIZATION.md:v2#C1]")
        self.assertTrue(all(j.state == "done" for j in pending_jobs))

        # Sửa phiên bản nguồn -> tài liệu phải quay về draft để tránh dùng index cũ
        doc_raw.with_user(self.manager_user).write({"version": "v2"})
        self.assertEqual(doc_raw.state, "draft")

    def test_02_rag_ask_citations_and_record_rules(self):
        """Luồng 2: Hỏi đáp RAG tôn trọng Record Rule và trả về đúng citations nguồn."""
        public_col = self.env["ai.collection"].with_user(self.manager_user).create({
            "name": "Public Docs",
            "code": "PUB-RAG",
            "allowed_group_ids": [Command.set([self.group_ai_user.id])],
        })
        secret_col = self.env["ai.collection"].with_user(self.manager_user).create({
            "name": "Secret Docs",
            "code": "SEC-RAG",
            "allowed_group_ids": [Command.set([self.group_project_manager.id])],
        })

        public_doc = self.env["ai.document"].with_user(self.manager_user).create({
            "name": "REQUIREMENTS.md",
            "file_name": "REQUIREMENTS.md",
            "collection_id": public_col.id,
            "version": "v1",
            "raw_content": (
                "# Quy định Local Only\n"
                "Hệ thống bắt buộc dùng Ollama Qwen 2.5 local tại 127.0.0.1 và không gọi API cloud.\n"
            ),
        })
        secret_doc = self.env["ai.document"].with_user(self.manager_user).create({
            "name": "SECRET_SPEC.md",
            "file_name": "SECRET_SPEC.md",
            "collection_id": secret_col.id,
            "version": "v1",
            "raw_content": (
                "# Bí mật nội bộ\n"
                "Mã khóa dự án mật là ZEBRA_CLASSIFIED_999.\n"
            ),
        })

        public_doc.with_user(self.manager_user).action_queue_index()
        secret_doc.with_user(self.manager_user).action_queue_index()
        with mute_logger("odoo.addons.erp_local_ai.models.ai_job"):
            self.env["ai.job"].with_user(self.manager_user).cron_process_pending_jobs()

        # Basic user chỉ đọc được public_doc và chunks của public_doc
        visible_docs = self.env["ai.document"].with_user(self.basic_user).search([])
        self.assertIn(public_doc, visible_docs)
        self.assertNotIn(secret_doc, visible_docs)

        visible_chunks = self.env["ai.chunk"].with_user(self.basic_user).search([])
        self.assertTrue(visible_chunks)
        self.assertNotIn(secret_doc.id, visible_chunks.mapped("document_id").ids)

        # Basic user không được phép queue index
        with self.assertRaises(AccessError):
            public_doc.with_user(self.basic_user).action_queue_index()

        # 2a. Mock Ollama trả lời thành công
        mock_reply = {
            "response": (
                "Hệ thống bắt buộc chạy Ollama Qwen 2.5 local và không gọi API cloud "
                "[REQUIREMENTS.md:v1#C1]."
            )
        }
        chat = self.env["ai.chat"].with_user(self.basic_user).create({
            "question": "Quy định dùng Ollama local như thế nào?",
        })
        with patch.object(
            rag_pipeline.urllib.request,
            "urlopen",
            return_value=_MockOllamaResponse(mock_reply),
        ):
            chat.with_user(self.basic_user).action_ask()

        self.assertEqual(chat.state, "answered")
        self.assertFalse(chat.used_fallback)
        self.assertIn("REQUIREMENTS.md", chat.citations)
        self.assertIn("[REQUIREMENTS.md:v1#C1]", chat.citations)
        self.assertNotIn("SECRET_SPEC.md", chat.citations)
        self.assertEqual(chat.verification_status, "pending_verifier")

        # 2b. Khi chưa kết nối được Ollama -> fallback vẫn hiển thị bằng chứng & citations
        chat_fallback = self.env["ai.chat"].with_user(self.basic_user).create({
            "question": "Ollama Qwen 2.5 local có gọi API cloud không?",
        })
        with patch.object(
            rag_pipeline.urllib.request,
            "urlopen",
            side_effect=urllib.error.URLError("Connection refused"),
        ):
            chat_fallback.with_user(self.basic_user).action_ask()

        self.assertEqual(chat_fallback.state, "answered")
        self.assertTrue(chat_fallback.used_fallback)
        self.assertIn("REQUIREMENTS.md", chat_fallback.citations)
        self.assertIn("[REQUIREMENTS.md:v1#C1]", chat_fallback.answer)

        # 2c. Hỏi từ khóa chỉ tồn tại trong tài liệu mật -> từ chối trả lời, không lộ dữ liệu
        chat_secret = self.env["ai.chat"].with_user(self.basic_user).create({
            "question": "ZEBRA_CLASSIFIED_999 là gì?",
        })
        chat_secret.with_user(self.basic_user).action_ask()
        self.assertEqual(chat_secret.verification_status, "abstained")
        self.assertNotIn("SECRET_SPEC.md", chat_secret.citations)
        self.assertNotIn("ZEBRA_CLASSIFIED_999", chat_secret.answer)

        # 2d. Cố tình chọn trực tiếp collection bị cấm -> AccessError
        chat_blocked = self.env["ai.chat"].with_user(self.basic_user).create({
            "question": "Thử đọc bộ sưu tập bị cấm",
            "collection_id": secret_col.id,
        })
        with self.assertRaises(AccessError):
            chat_blocked.with_user(self.basic_user).action_ask()

    def test_03_local_only_and_markdown_validation(self):
        """Chặn endpoint cloud bên ngoài và chặn file không phải định dạng .md."""
        with self.assertRaises(ValueError):
            generate_answer_qwen25(
                "Câu hỏi thử nghiệm",
                [{"citation_key": "[doc:v1#C1]", "heading": "H", "content": "C"}],
                ollama_url="https://api.openai.com/v1/chat/completions",
            )

        collection = self.env["ai.collection"].with_user(self.manager_user).create({
            "name": "Validation Col",
            "code": "VAL-COL",
        })
        with self.assertRaises(ValidationError):
            self.env["ai.document"].with_user(self.manager_user).create({
                "name": "Invalid File",
                "file_name": "notes.txt",
                "collection_id": collection.id,
                "raw_content": "Nội dung",
            })

    def test_04_job_failure_marks_error_via_savepoint(self):
        """Khi index lỗi, job chuyển failed và tài liệu chuyển error mà không cần commit."""
        collection = self.env["ai.collection"].with_user(self.manager_user).create({
            "name": "Error Col",
            "code": "ERR-COL",
        })
        doc = self.env["ai.document"].with_user(self.manager_user).create({
            "name": "BROKEN.md",
            "file_name": "BROKEN.md",
            "collection_id": collection.id,
            "raw_content": "# Hợp lệ ban đầu\nNội dung",
        })
        doc.with_user(self.manager_user).action_queue_index()
        doc.with_user(self.manager_user).write({"raw_content": ""})

        with mute_logger("odoo.addons.erp_local_ai.models.ai_job"):
            self.env["ai.job"].with_user(self.manager_user).cron_process_pending_jobs()
        job = self.env["ai.job"].with_user(self.manager_user).search([
            ("document_id", "=", doc.id),
        ], limit=1)
        self.assertEqual(job.state, "failed")
        self.assertTrue(job.log_message)
        self.assertEqual(doc.state, "error")
        self.assertTrue(doc.last_error)
