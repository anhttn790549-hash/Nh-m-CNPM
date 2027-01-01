from odoo import fields, models
from odoo.exceptions import AccessError, ValidationError

from .project_milestone_acceptance import ProjectMilestoneAcceptance


class ProjectMilestoneReviewer(models.Model):
    _inherit = "student.milestone.acceptance"

    reviewed_by_id = fields.Many2one(
        "res.users",
        string="Người thực hiện nghiệm thu",
        readonly=True,
        copy=False,
    )

    reviewed_at = fields.Datetime(
        string="Thời điểm nghiệm thu",
        readonly=True,
        copy=False,
    )

    def _check_reviewer_permission(self):
        for record in self:
            if not record.reviewer_id:
                raise ValidationError(
                    "Chưa chỉ định người nghiệm thu."
                )

            if record.reviewer_id != self.env.user:
                raise AccessError(
                    "Bạn không phải người nghiệm thu được chỉ định."
                )

            if record.create_uid == self.env.user:
                raise AccessError(
                    "Người tạo hồ sơ không được tự nghiệm thu."
                )

            if not self.env.user.has_group("base.group_system"):
                raise AccessError(
                    "Bạn chưa có quyền nghiệm thu."
                )

    def _apply_review_decision(self, decision):
        self.ensure_one()

        if self.state != "submitted":
            raise ValidationError(
                "Chỉ hồ sơ đã gửi mới được quyết định."
            )

        self._check_reviewer_permission()

        if decision == "returned":
            if not (self.review_note or "").strip():
                raise ValidationError(
                    "Phải ghi lý do trả lại hồ sơ."
                )

        if decision not in ("accepted", "returned"):
            raise ValidationError(
                "Quyết định nghiệm thu không hợp lệ."
            )

        # Chi duong nghiep vu da kiem tra moi duoc
        # vuot qua write() khoa trang thai cua model goc.
        return super(ProjectMilestoneAcceptance, self).write({
            "state": decision,
            "reviewed_by_id": self.env.user.id,
            "reviewed_at": fields.Datetime.now(),
        })

    def action_accept(self):
        for record in self:
            record._apply_review_decision("accepted")
        return True

    def action_return(self):
        for record in self:
            record._apply_review_decision("returned")
        return True

    def write(self, vals):
        if {"reviewed_by_id", "reviewed_at"} & set(vals):
            raise AccessError(
                "Không được tự chỉnh sửa thông tin quyết định."
            )

        for record in self:
            if record.state in ("accepted", "returned"):
                if "review_note" in vals:
                    raise ValidationError(
                        "Không được sửa ghi chú sau quyết định."
                    )

            if record.state == "submitted":
                if "review_note" in vals:
                    record._check_reviewer_permission()

        return super().write(vals)