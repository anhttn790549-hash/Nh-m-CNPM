from odoo import fields, models
from odoo.exceptions import UserError


class StudentBlockerWizard(models.TransientModel):
    _name = "student.blocker.wizard"
    _description = "Update Project Task Blocker"

    task_id = fields.Many2one(
        "project.task",
        string="Nhiệm vụ",
        required=True,
        readonly=True,
    )

    expected_version = fields.Integer(
        string="Phiên bản ban đầu",
        required=True,
        readonly=True,
    )

    blocked = fields.Boolean(
        string="Có vướng mắc",
    )

    reason = fields.Text(
        string="Nguyên nhân vướng mắc",
    )

    owner_id = fields.Many2one(
        "res.users",
        string="Người phụ trách xử lý",
    )

    def action_confirm(self):
        self.ensure_one()

        if not self.task_id:
            raise UserError("Không tìm thấy nhiệm vụ.")

        self.task_id.action_update_student_blocker(
            expected_version=self.expected_version,
            blocked=self.blocked,
            reason=self.reason or "",
            owner_id=self.owner_id.id or False,
        )

        return {"type": "ir.actions.act_window_close"}