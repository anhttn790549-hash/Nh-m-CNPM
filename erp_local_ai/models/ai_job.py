# -*- coding: utf-8 -*-
import logging

from odoo import api, fields, models
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)


class AiJob(models.Model):
    _name = "ai.job"
    _description = "AI Background Job"
    _order = "create_date desc, id desc"

    name = fields.Char(string="Tên job", compute="_compute_name", store=True)
    job_type = fields.Selection(
        [("index_doc", "Index tài liệu (.md)")],
        string="Loại job",
        default="index_doc",
        required=True,
    )
    document_id = fields.Many2one(
        "ai.document",
        string="Tài liệu",
        ondelete="cascade",
        index=True,
    )
    collection_id = fields.Many2one(
        "ai.collection",
        related="document_id.collection_id",
        string="Bộ sưu tập",
        store=True,
        readonly=True,
    )
    target_version = fields.Char(string="Phiên bản mục tiêu", readonly=True)
    requested_by_id = fields.Many2one(
        "res.users",
        string="Người yêu cầu",
        default=lambda self: self.env.user,
        readonly=True,
    )
    state = fields.Selection(
        [
            ("pending", "Đang chờ"),
            ("running", "Đang chạy"),
            ("done", "Hoàn tất"),
            ("failed", "Thất bại"),
        ],
        string="Trạng thái",
        default="pending",
        required=True,
        index=True,
    )
    attempts = fields.Integer(string="Số lần thử", default=0, readonly=True)
    max_attempts = fields.Integer(string="Số lần thử tối đa", default=3)
    started_at = fields.Datetime(string="Bắt đầu lúc", readonly=True)
    finished_at = fields.Datetime(string="Kết thúc lúc", readonly=True)
    log_message = fields.Text(string="Nhật ký xử lý", readonly=True)

    @api.depends("job_type", "document_id.name", "target_version")
    def _compute_name(self):
        for job in self:
            doc_label = job.document_id.name or "N/A"
            ver_label = f" ({job.target_version})" if job.target_version else ""
            job.name = f"[{job.job_type}] {doc_label}{ver_label}"

    def _check_manager_or_superuser(self):
        if not (
            self.env.is_superuser()
            or self.env.user.has_group("erp_local_ai.group_ai_manager")
        ):
            raise AccessError(
                "Chỉ Quản lý AI (group_ai_manager) hoặc hệ thống mới được phép thực thi job."
            )

    def _process_single_job(self):
        self.ensure_one()
        now = fields.Datetime.now()
        self.write({
            "state": "running",
            "started_at": now,
            "attempts": self.attempts + 1,
        })

        if self.job_type != "index_doc":
            self.write({
                "state": "failed",
                "finished_at": fields.Datetime.now(),
                "log_message": f"Loại job không được hỗ trợ: {self.job_type}",
            })
            return False

        if not self.document_id:
            self.write({
                "state": "failed",
                "finished_at": fields.Datetime.now(),
                "log_message": "Tài liệu nguồn không còn tồn tại.",
            })
            return False

        doc = self.document_id
        try:
            # Savepoint isolates partial failures without calling env.cr.commit().
            with self.env.cr.savepoint():
                chunk_count = doc._process_indexing()
            self.write({
                "state": "done",
                "finished_at": fields.Datetime.now(),
                "log_message": (
                    f"Đã index thành công {chunk_count} chunk cho tài liệu "
                    f"'{doc.name}' (phiên bản {doc.version})."
                ),
            })
            return True
        except Exception as exc:  # pylint: disable=broad-exception-caught
            error_message = str(exc)
            _logger.exception("AI job %s failed for document %s", self.id, doc.id)
            doc.with_context(skip_reset_state=True).write({
                "state": "error",
                "last_error": error_message,
            })
            self.write({
                "state": "failed",
                "finished_at": fields.Datetime.now(),
                "log_message": error_message,
            })
            return False

    def action_run_now(self):
        self._check_manager_or_superuser()
        for job in self.filtered(lambda j: j.state in ("pending", "failed")):
            job._process_single_job()
        return True

    def action_reset_pending(self):
        self._check_manager_or_superuser()
        for job in self.filtered(lambda j: j.state == "failed"):
            job.write({
                "state": "pending",
                "log_message": "Đã đưa job trở lại hàng đợi.",
            })
            if job.document_id:
                job.document_id.with_context(skip_reset_state=True).write({
                    "state": "queued",
                    "last_error": False,
                })
        return True

    @api.model
    def cron_process_pending_jobs(self, limit=20):
        """Xử lý theo lô các job `pending` qua `ir.cron` (không gọi `cr.commit()`)."""
        self._check_manager_or_superuser()
        batch_limit = max(1, int(limit or 20))
        pending_jobs = self.search(
            [("state", "=", "pending")],
            order="id asc",
            limit=batch_limit,
        )
        processed = 0
        for job in pending_jobs:
            job._process_single_job()
            processed += 1
        return processed
