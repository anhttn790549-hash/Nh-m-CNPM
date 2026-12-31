from odoo import models
from odoo.exceptions import ValidationError


class ProjectAcceptanceAttachment(models.Model):
    _inherit = "ir.attachment"

    def _check_acceptance_evidence_lock(self):
        if not self:
            return

        Acceptance = self.env[
            "student.milestone.acceptance"
        ].sudo()

        locked_acceptances = Acceptance.search([
            ("state", "in", [
                "submitted",
                "accepted",
                "returned",
            ]),
            ("evidence_attachment_ids", "in", self.ids),
        ], limit=1)

        if locked_acceptances:
            raise ValidationError(
                "Không được sửa hoặc xóa file minh chứng "
                "đã gửi nghiệm thu."
            )

    def write(self, vals):
        protected_fields = {
            "datas",
            "raw",
            "name",
            "mimetype",
            "type",
            "url",
            "res_model",
            "res_id",
            "public",
            "access_token",
        }

        if protected_fields.intersection(vals):
            self._check_acceptance_evidence_lock()

        return super().write(vals)

    def unlink(self):
        self._check_acceptance_evidence_lock()
        return super().unlink()