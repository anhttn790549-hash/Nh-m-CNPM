from odoo import fields, models
from odoo.exceptions import ValidationError


class ProjectMilestoneAcceptance(models.Model):
    _name = "student.milestone.acceptance"
    _description = "Project Milestone Acceptance"
    _inherit = ["mail.thread"]
    _order = "id desc"

    # 1. Thong tin ho so

    name = fields.Char(
        string="Tên hồ sơ nghiệm thu",
        required=True,
        tracking=True,
    )

    milestone_id = fields.Many2one(
        "project.milestone",
        string="Mốc bàn giao",
        required=True,
        ondelete="restrict",
        tracking=True,
    )

    project_id = fields.Many2one(
        "project.project",
        string="Dự án",
        related="milestone_id.project_id",
        store=True,
        readonly=True,
    )

    # 2. Tieu chi nghiem thu

    acceptance_criteria = fields.Text(
        string="Tiêu chí nghiệm thu",
        required=True,
    )

    # 3. Minh chung nghiem thu

    evidence_description = fields.Text(
        string="Mô tả minh chứng",
    )

    evidence_version = fields.Char(
        string="Phiên bản minh chứng",
    )

    evidence_attachment_ids = fields.Many2many(
        "ir.attachment",
        "student_acceptance_attachment_rel",
        "acceptance_id",
        "attachment_id",
        string="Tài liệu minh chứng",
        copy=False,
    )

    # 4. Nguoi nghiem thu

    reviewer_id = fields.Many2one(
        "res.users",
        string="Người nghiệm thu dự kiến",
    )

    # 5. Trang thai

    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("submitted", "Đề nghị nghiệm thu"),
            ("accepted", "Chấp nhận"),
            ("returned", "Trả lại"),
        ],
        string="Trạng thái nghiệm thu",
        default="draft",
        required=True,
        tracking=True,
    )

    review_note = fields.Text(
        string="Ghi chú nghiệm thu",
    )

    # 6. Gui de nghi nghiem thu

    def action_submit(self):
        for record in self:

            if record.state != "draft":
                raise ValidationError(
                    "Chỉ hồ sơ ở trạng thái Nháp mới được gửi."
                )

            if not (record.acceptance_criteria or "").strip():
                raise ValidationError(
                    "Phải có tiêu chí nghiệm thu."
                )

            if not (record.evidence_description or "").strip():
                raise ValidationError(
                    "Phải mô tả minh chứng."
                )

            if not (record.evidence_version or "").strip():
                raise ValidationError(
                    "Phải ghi phiên bản minh chứng."
                )

            if not record.evidence_attachment_ids:
                raise ValidationError(
                    "Phải đính kèm ít nhất một file minh chứng."
                )

            record.state = "submitted"

        return True