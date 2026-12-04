# Copyright 2026
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging
import os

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
        help="Result of the last storage audit of the underlying file.",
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
        storage_code, separator, path = fname.partition("://")
        if separator:
            # fs_attachment-managed storage (fname like "<code>://...")
            return self._fs_audit_check_storage(storage_code, path, fname)
        # Local filestore (non-fs). Best-effort check.
        try:
            full_path = self._full_path(fname)
        except Exception as err:
            return "error", f"{type(err).__name__}: {err}"
        if os.path.exists(full_path):
            return "ok", False
        return "missing", f"Missing filestore file: {fname}"

    def _fs_audit_check_storage(self, storage_code, path, fname):
        """Check a file held by an ``fs.storage``.

        The storage is looked up from the ``store_fname`` scheme instead of
        relying on ``_is_file_from_a_storage()``: the latter ignores disabled
        storages, which would make the audit look for the object in the local
        filestore and report a false "missing".
        """
        storage = self.env["fs.storage"].sudo().get_by_code(storage_code)
        if not storage:
            return "error", f"Unknown storage code: {storage_code}"
        try:
            fs, _storage, fs_path = self._fs_parse_store_fname(fname)
            exists = fs.exists(fs_path)
        except Exception as err:
            return "error", f"{type(err).__name__}: {err}"
        if exists:
            return "ok", False
        return "missing", f"Missing object: {fname}"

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
        """Audit the attachments that have not been checked (or failed).

        Called by the "FS Attachment: Audit Storage" scheduled action.
        """
        base_domain = [
            ("store_fname", "!=", False),
            "|",
            ("fs_audit_state", "=", "unchecked"),
            ("fs_audit_state", "=", False),
        ]
        attachments = self.search(base_domain + list(domain or []), limit=limit)
        attachments.action_audit_fs_storage()
        return True
