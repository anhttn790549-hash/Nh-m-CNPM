from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class ProjectTask(models.Model):
    _inherit = "project.task"

    # ==================================================
    # 1. INTERNAL REVIEW
    # ==================================================

    student_review_notes = fields.Text(
        string="Ghi chú kiểm tra nội bộ",
        help="Ghi chú thử nghiệm phục vụ kiểm tra module Project.",
    )

    # ==================================================
    # 2. BLOCKER FIELDS
    # ==================================================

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

    # ==================================================
    # 3. VALIDATION
    # ==================================================

    @api.constrains("student_blocked", "student_block_reason")
    def _check_student_block_reason(self):
        for task in self:
            if task.student_blocked and not (
                task.student_block_reason or ""
            ).strip():
                raise ValidationError(
                    "Bạn phải nhập nguyên nhân khi "
                    "đánh dấu công việc có vướng mắc."
                )

    # ==================================================
    # 4. CREATE
    # ==================================================

    @api.model_create_multi
    def create(self, vals_list):
        prepared_vals = []

        for vals in vals_list:
            vals = dict(vals)

            if vals.get("student_blocked"):
                if not (vals.get("student_block_reason") or "").strip():
                    raise ValidationError(
                        "Bạn phải nhập nguyên nhân vướng mắc."
                    )

                vals["student_blocked_since"] = fields.Datetime.now()
            else:
                vals["student_blocked_since"] = False

            prepared_vals.append(vals)

        return super().create(prepared_vals)

    # ==================================================
    # 5. PROTECT DIRECT ORM WRITES
    # ==================================================

    def write(self, vals):
        protected_fields = {
            "student_blocked",
            "student_block_reason",
            "student_block_owner_id",
            "student_blocked_since",
            "student_block_version",
        }

        if protected_fields.intersection(vals):
            raise UserError(
                "Không được cập nhật trực tiếp thông tin vướng mắc. "
                "Vui lòng sử dụng chức năng Cập nhật vướng mắc."
            )

        return super().write(vals)

    # ==================================================
    # 6. VERSION-AWARE BLOCKER UPDATE
    # ==================================================

    def action_update_student_blocker(
        self,
        expected_version,
        blocked,
        reason,
        owner_id=False,
    ):
        self.ensure_one()
        self.check_access("write")

        # Lock the task row within the current transaction.
        self.env.cr.execute(
            "SELECT id FROM project_task "
            "WHERE id = %s FOR UPDATE",
            (self.id,),
        )

        # Reload the version after acquiring the lock.
        self.invalidate_recordset(["student_block_version"])

        current_version = self.student_block_version

        if current_version != expected_version:
            raise UserError(
                "Dữ liệu vướng mắc đã được cập nhật. "
                "Vui lòng tải lại nhiệm vụ trước khi sửa."
            )

        reason = reason or ""

        if blocked and not reason.strip():
            raise ValidationError(
                "Bạn phải nhập nguyên nhân khi "
                "đánh dấu công việc có vướng mắc."
            )

        vals = {
            "student_blocked": blocked,
            "student_block_reason": reason or False,
            "student_block_owner_id": owner_id or False,
            "student_block_version": current_version + 1,
        }

        if blocked and not self.student_blocked:
            vals["student_blocked_since"] = fields.Datetime.now()

        elif not blocked:
            vals["student_blocked_since"] = False

        # Call the parent write implementation after validation.
        # This avoids the direct-write guard above.
        super(ProjectTask, self).write(vals)

        return True

    # ==================================================
    # 7. OPEN BLOCKER WIZARD
    # ==================================================

    def action_open_student_blocker_wizard(self):
        self.ensure_one()
        self.check_access("write")

        return {
            "type": "ir.actions.act_window",
            "name": "Cập nhật vướng mắc",
            "res_model": "student.blocker.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_task_id": self.id,
                "default_expected_version": self.student_block_version,
                "default_blocked": self.student_blocked,
                "default_reason": self.student_block_reason or "",
                "default_owner_id": (
                    self.student_block_owner_id.id or False
                ),
            },
        }