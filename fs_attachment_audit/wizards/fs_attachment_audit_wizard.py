# Copyright 2026
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class FsAttachmentAuditWizard(models.TransientModel):
    _name = "fs.attachment.audit.wizard"
    _description = "Audit Attachment Storage"

    mode = fields.Selection(
        [
            ("selected", "Selected Attachments"),
            ("domain", "Domain Filter"),
        ],
        default="selected",
        required=True,
    )
    storage_id = fields.Many2one("fs.storage", string="Filesystem Storage")
    res_model = fields.Char(string="Resource Model")
    missing_only = fields.Boolean(
        string="Only Unchecked/Missing/Error",
        default=False,
    )
    limit = fields.Integer(default=500)

    def _build_domain(self):
        self.ensure_one()
        domain = [("store_fname", "!=", False)]
        if self.storage_id:
            domain.append(("fs_storage_id", "=", self.storage_id.id))
        if self.res_model:
            domain.append(("res_model", "=", self.res_model))
        if self.missing_only:
            domain.append(("fs_audit_state", "in", ["unchecked", False, "missing", "error"]))
        return domain

    def action_run(self):
        self.ensure_one()
        if self.mode == "selected":
            attachments = self.env["ir.attachment"].browse(
                self.env.context.get("active_ids", [])
            )
        else:
            attachments = self.env["ir.attachment"].search(
                self._build_domain(), limit=self.limit or None
            )
        attachments.action_audit_fs_storage()
        action = self.env.ref("base.action_attachment").read()[0]
        action["domain"] = [("id", "in", attachments.ids)]
        action["context"] = {"search_default_fs_audit_missing": 1}
        return action
