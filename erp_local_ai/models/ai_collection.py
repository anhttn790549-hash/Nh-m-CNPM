# -*- coding: utf-8 -*-
from odoo import Command, api, fields, models
from odoo.exceptions import ValidationError


class AiCollection(models.Model):
    _name = "ai.collection"
    _description = "AI Document Collection"
    _order = "code, name"

    def _default_allowed_group_ids(self):
        group = self.env.ref("erp_local_ai.group_ai_user", raise_if_not_found=False)
        return [Command.link(group.id)] if group else []

    name = fields.Char(string="Tên bộ sưu tập", required=True)
    code = fields.Char(string="Mã bộ sưu tập", required=True, index=True, copy=False)
    version = fields.Char(string="Phiên bản", default="1.0", required=True)
    description = fields.Text(string="Mô tả")
    active = fields.Boolean(string="Đang hoạt động", default=True)
    project_id = fields.Many2one(
        "project.project",
        string="Dự án liên quan",
        ondelete="set null",
    )
    allowed_group_ids = fields.Many2many(
        "res.groups",
        "ai_collection_res_groups_rel",
        "collection_id",
        "group_id",
        string="Nhóm được phép đọc",
        default=_default_allowed_group_ids,
        help=(
            "Chỉ người dùng thuộc các nhóm này (trực tiếp hoặc kế thừa) "
            "mới đọc được tài liệu và đoạn trích trong bộ sưu tập."
        ),
    )
    document_ids = fields.One2many(
        "ai.document",
        "collection_id",
        string="Danh sách tài liệu",
    )
    document_count = fields.Integer(
        string="Số tài liệu",
        compute="_compute_document_count",
    )
    indexed_document_count = fields.Integer(
        string="Đã index",
        compute="_compute_document_count",
    )

    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "Mã bộ sưu tập phải là duy nhất!",
    )

    @api.constrains("code")
    def _check_code_not_blank(self):
        for rec in self:
            if not rec.code or not rec.code.strip():
                raise ValidationError("Mã bộ sưu tập không được để trống.")

    @api.depends("document_ids.state")
    def _compute_document_count(self):
        for rec in self:
            rec.document_count = len(rec.document_ids)
            rec.indexed_document_count = len(
                rec.document_ids.filtered(lambda d: d.state == "indexed")
            )

    def action_view_documents(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": f"Tài liệu - {self.name}",
            "res_model": "ai.document",
            "view_mode": "list,form",
            "domain": [("collection_id", "=", self.id)],
            "context": {"default_collection_id": self.id},
        }
