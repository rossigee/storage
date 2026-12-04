# Copyright 2026
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "FS Attachment Audit",
    "summary": "Audit attachment storage and flag missing/broken objects",
    "version": "18.0.1.0.0",
    "category": "Technical Settings",
    "website": "https://github.com/OCA/storage",
    "author": "Winston Zeddemore, Golder, Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "depends": ["fs_attachment"],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_cron.xml",
        "views/ir_attachment_views.xml",
        "wizards/fs_attachment_audit_wizard_views.xml",
    ],
    "installable": True,
    "development_status": "Beta",
}
