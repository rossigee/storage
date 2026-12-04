# Copyright 2026
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import os
import shutil
import tempfile

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestFSAttachmentAudit(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temp_dir = tempfile.mkdtemp()
        cls.temp_backend = cls.env["fs.storage"].create(
            {
                "name": "Temp FS Storage",
                "protocol": "file",
                "code": "tmp_dir",
                "directory_path": cls.temp_dir,
            }
        )
        cls.attachment_model = cls.env["ir.attachment"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_dir, ignore_errors=True)
        super().tearDownClass()

    def _create_attachment(self, name="test.txt", content=b"This is a test attachment"):
        return self.attachment_model.with_context(
            storage_location=self.temp_backend.code,
            force_storage_key=name,
        ).create({"name": name, "raw": content})

    def _remove_stored_file(self, attachment):
        path = attachment.store_fname.split("://")[1]
        os.remove(os.path.join(self.temp_dir, path))

    def test_audit_existing_file(self):
        attachment = self._create_attachment()
        self.assertEqual(attachment.fs_audit_state, "unchecked")
        attachment.action_audit_fs_storage()
        self.assertEqual(attachment.fs_audit_state, "ok")
        self.assertFalse(attachment.fs_audit_message)
        self.assertTrue(attachment.fs_audit_last_check)

    def test_audit_missing_file(self):
        attachment = self._create_attachment()
        self._remove_stored_file(attachment)
        attachment.action_audit_fs_storage()
        self.assertEqual(attachment.fs_audit_state, "missing")
        self.assertIn("Missing object", attachment.fs_audit_message)

    def test_audit_unknown_storage(self):
        attachment = self._create_attachment()
        attachment._force_write_store_fname("unknown_code://some/path.txt")
        attachment.action_audit_fs_storage()
        self.assertEqual(attachment.fs_audit_state, "error")
        self.assertIn("Unknown storage code", attachment.fs_audit_message)

    def test_audit_db_attachment(self):
        self.env["ir.config_parameter"].sudo().set_param("ir_attachment.location", "db")
        attachment = self.attachment_model.create(
            {"name": "test.txt", "raw": b"This is a test attachment in db"}
        )
        self.assertFalse(attachment.store_fname)
        state, _message = attachment._fs_audit_check_one()
        self.assertEqual(state, "ok")

    def test_cron_audits_unchecked_attachments(self):
        attachment = self._create_attachment()
        self.env["ir.attachment"].cron_audit_fs_storage()
        self.assertEqual(attachment.fs_audit_state, "ok")

    def test_wizard_selected_attachments(self):
        attachment = self._create_attachment()
        wizard = (
            self.env["fs.attachment.audit.wizard"]
            .with_context(active_ids=attachment.ids)
            .create({})
        )
        action = wizard.action_run()
        self.assertEqual(attachment.fs_audit_state, "ok")
        self.assertEqual(action["domain"], [("id", "in", attachment.ids)])

    def test_wizard_domain_filter(self):
        attachment = self._create_attachment()
        wizard = self.env["fs.attachment.audit.wizard"].create(
            {"mode": "domain", "storage_id": self.temp_backend.id}
        )
        wizard.action_run()
        self.assertEqual(attachment.fs_audit_state, "ok")

    def test_wizard_without_selection(self):
        wizard = self.env["fs.attachment.audit.wizard"].create({})
        with self.assertRaises(UserError):
            wizard.action_run()
