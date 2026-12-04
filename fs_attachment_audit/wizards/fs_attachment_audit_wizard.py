# Copyright 2026
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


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
        help="Only audit the attachments that were never checked or whose last "
        "check reported a missing object or an error.",
    )
    limit = fields.Integer(
        default=500,
        help="Maximum number of attachments to audit in a single run.",
    )

    @api.constrains("limit")
    def _check_limit(self):
        for wizard in self:
            if wizard.limit < 1:
                raise ValidationError(_("The limit must be at least 1."))

    def _build_domain(self):
        self.ensure_one()
        domain = [("store_fname", "!=", False)]
        if self.storage_id:
            domain.append(("fs_storage_id", "=", self.storage_id.id))
        if self.res_model:
            domain.append(("res_model", "=", self.res_model))
        if self.missing_only:
            domain.extend(
                [
                    "|",
                    ("fs_audit_state", "=", False),
                    ("fs_audit_state", "in", ["unchecked", "missing", "error"]),
                ]
            )
        return domain

    def action_run(self):
        self.ensure_one()
        if self.mode == "selected":
            attachment_ids = self.env.context.get("active_ids") or []
            if not attachment_ids:
                raise UserError(_("Select at least one attachment to audit."))
            if len(attachment_ids) > self.limit:
                raise UserError(
                    _(
                        "%(count)s attachments are selected but the limit is "
                        "%(limit)s. Select fewer attachments or raise the limit.",
                        count=len(attachment_ids),
                        limit=self.limit,
                    )
                )
            attachments = self.env["ir.attachment"].browse(attachment_ids)
        else:
            attachments = self.env["ir.attachment"].search(
                self._build_domain(), limit=self.limit
            )
        attachments.action_audit_fs_storage()
        action = self.env["ir.actions.act_window"]._for_xml_id("base.action_attachment")
        action["domain"] = [("id", "in", attachments.ids)]
        return action
