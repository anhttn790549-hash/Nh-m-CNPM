from odoo import fields, models


class ProjectTask(models.Model):
    _inherit = "project.task"

    student_review_notes = fields.Text(
        string="Ghi chú kiểm tra nội bộ",
        help="Ghi chú thử nghiệm phục vụ kiểm tra module Project."
    )