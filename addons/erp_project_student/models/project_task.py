from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProjectTask(models.Model):
    _inherit = "project.task"

    student_review_notes = fields.Text(
        string="Ghi chú kiểm tra nội bộ",
        help="Ghi chú thử nghiệm phục vụ kiểm tra module Project.",
    )

    student_blocked = fields.Boolean(
        string="Có vướng mắc",
        default=False,
        tracking=True,
    )

    student_block_reason = fields.Text(
        string="Nguyên nhân vướng mắc",
        tracking=True,
    )

    student_block_owner_id = fields.Many2one(
        "res.users",
        string="Người phụ trách xử lý",
        tracking=True,
    )

    student_blocked_since = fields.Datetime(
        string="Thời điểm ghi nhận vướng mắc",
        readonly=True,
        copy=False,
    )

    student_block_version = fields.Integer(
        string="Phiên bản Blocker",
        default=0,
        readonly=True,
        copy=False,
    )

    def action_update_student_blocker(
        self,
        expected_version,
        blocked,
        reason,
        owner_id=False,
    ):
        self.ensure_one()
        self.check_access("write")

        self.env.cr.execute(
            "SELECT id FROM project_task WHERE id = %s FOR UPDATE",
            (self.id,),
        )

        self.invalidate_recordset(["student_block_version"])

        current_version = self.student_block_version

        if current_version != expected_version:
            raise UserError(
                "Dữ liệu vướng mắc đã được cập nhật. "
                "Vui lòng tải lại nhiệm vụ trước khi sửa."
            )

        if blocked and not (reason or "").strip():
            raise ValidationError(
                "Bạn phải nhập nguyên nhân khi đánh dấu công việc có vướng mắc."
            )

        self.write({
            "student_blocked": blocked,
            "student_block_reason": reason,
            "student_block_owner_id": owner_id,
            "student_block_version": current_version + 1,
        })

        return True

    @api.constrains("student_blocked", "student_block_reason")
    def _check_student_block_reason(self):
        for task in self:
            if task.student_blocked and not (
                task.student_block_reason or ""
            ).strip():
                raise ValidationError(
                    "Bạn phải nhập nguyên nhân khi đánh dấu công việc có vướng mắc."
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("student_blocked"):
                vals["student_blocked_since"] = fields.Datetime.now()
            else:
                vals["student_blocked_since"] = False

        return super().create(vals_list)

    def write(self, vals):
        if "student_blocked" not in vals:
            return super().write(vals)

        if vals["student_blocked"]:
            for task in self:
                task_vals = dict(vals)

                if not task.student_blocked:
                    task_vals["student_blocked_since"] = fields.Datetime.now()

                super(ProjectTask, task).write(task_vals)
        else:
            vals["student_blocked_since"] = False
            return super().write(vals)

        return True