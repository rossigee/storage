# Copyright 2026
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    fs_audit_state = fields.Selection(
        [
            ("unchecked", "Unchecked"),
            ("ok", "OK"),
            ("missing", "Missing"),
            ("error", "Error"),
        ],
        string="Storage Audit State",
        default="unchecked",
        copy=False,
        index=True,
        readonly=True,
    )
    fs_audit_last_check = fields.Datetime(
        string="Storage Audit Last Check",
        copy=False,
        readonly=True,
    )
    fs_audit_message = fields.Char(
        string="Storage Audit Message",
        copy=False,
        readonly=True,
    )

    def _fs_audit_reset(self):
        self.write(
            {
                "fs_audit_state": "unchecked",
                "fs_audit_last_check": False,
                "fs_audit_message": False,
            }
        )

    def _fs_audit_set_result(self, state, message=False):
        self.write(
            {
                "fs_audit_state": state,
                "fs_audit_last_check": fields.Datetime.now(),
                "fs_audit_message": message or False,
            }
        )

    def _fs_audit_check_one(self):
        """Check one attachment's underlying storage.

        Returns (state, message).
        """
        self.ensure_one()
        fname = self.store_fname
        if not fname:
            # db-stored or no binary; nothing to verify on external storage
            return "ok", "No store_fname (db/no file)"

        # fs_attachment-managed storage (fname like "<code>://...")
        if self._is_file_from_a_storage(fname):
            try:
                fs, _storage_code, path = self._fs_parse_store_fname(fname)
            except Exception as err:
                return "error", f"{type(err).__name__}: {err}"
            try:
                exists = fs.exists(path)
            except Exception as err:
                return "error", f"{type(err).__name__}: {err}"
            if exists:
                return "ok", False
            return "missing", f"Missing object: {fname}"

        # Local filestore (non-fs). Best-effort check.
        try:
            full_path = self._full_path(fname)
        except Exception as err:
            return "error", f"{type(err).__name__}: {err}"
        try:
            import os

            exists = os.path.exists(full_path)
        except Exception as err:
            return "error", f"{type(err).__name__}: {err}"
        if exists:
            return "ok", False
        return "missing", f"Missing filestore file: {fname}"

    def action_audit_fs_storage(self):
        """Audit selected attachments and store result on each record."""
        for attachment in self:
            try:
                state, message = attachment._fs_audit_check_one()
            except Exception as err:
                _logger.exception(
                    "Storage audit failed for attachment %s (%s)",
                    attachment.id,
                    attachment.store_fname,
                )
                state, message = "error", f"{type(err).__name__}: {err}"
            attachment._fs_audit_set_result(state, message)
        return True

    @api.model
    def cron_audit_fs_storage(self, domain=None, limit=500):
        """Cron-friendly audit for unchecked/broken attachments."""
        domain = list(domain or [])
        base_domain = [
            ("store_fname", "!=", False),
            "|",
            ("fs_audit_state", "=", "unchecked"),
            ("fs_audit_state", "=", False),
        ]
        attachments = self.search(base_domain + domain, limit=limit)
        attachments.action_audit_fs_storage()
        return True
