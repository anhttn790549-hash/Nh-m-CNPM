import base64

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestAcceptanceAttachmentLock(TransactionCase):

    def setUp(self):
        super().setUp()

        self.project = self.env["project.project"].create({
            "name": "TEST-MF04-ATTACHMENT-PROJECT",
        })

        self.milestone = self.env["project.milestone"].create({
            "name": "TEST-MF04-ATTACHMENT-MILESTONE",
            "project_id": self.project.id,
        })

        self.acceptance = self.env[
            "student.milestone.acceptance"
        ].create({
            "name": "TEST-MF04-ATTACHMENT",
            "milestone_id": self.milestone.id,
            "acceptance_criteria": "Hoan thanh thiet ke",
            "evidence_description": "Tai lieu thiet ke",
            "evidence_version": "v1.0",
        })

        self.attachment = self.env["ir.attachment"].create({
            "name": "mf04_evidence.txt",
            "type": "binary",
            "datas": base64.b64encode(
                b"Original evidence"
            ).decode("ascii"),
            "mimetype": "text/plain",
            "res_model": "student.milestone.acceptance",
            "res_id": self.acceptance.id,
        })

        self.acceptance.write({
            "evidence_attachment_ids": [
                (4, self.attachment.id),
            ],
        })

    def _submit(self):
        self.acceptance.action_submit()
        self.assertEqual(
            self.acceptance.state,
            "submitted",
        )

    def test_01_draft_attachment_can_be_edited(self):
        self.attachment.write({
            "name": "draft_updated.txt",
        })

        self.assertEqual(
            self.attachment.name,
            "draft_updated.txt",
        )

    def test_02_submitted_attachment_cannot_be_edited(self):
        self._submit()

        with self.assertRaises(ValidationError):
            self.attachment.write({
                "datas": base64.b64encode(
                    b"Modified evidence"
                ).decode("ascii"),
            })

    def test_03_submitted_attachment_cannot_be_deleted(self):
        self._submit()

        with self.assertRaises(ValidationError):
            self.attachment.unlink()

        self.assertTrue(self.attachment.exists())

    def test_04_submitted_attachment_cannot_be_renamed(self):
        self._submit()

        with self.assertRaises(ValidationError):
            self.attachment.write({
                "name": "renamed_evidence.txt",
            })

    def test_05_submitted_attachment_cannot_be_made_public(self):
        self._submit()

        with self.assertRaises(ValidationError):
            self.attachment.write({
                "public": True,
            })

    def test_06_unrelated_attachment_can_be_edited(self):
        other = self.env["ir.attachment"].create({
            "name": "unrelated.txt",
            "type": "binary",
            "datas": base64.b64encode(
                b"Unrelated file"
            ).decode("ascii"),
            "mimetype": "text/plain",
        })

        self._submit()

        other.write({
            "name": "unrelated_updated.txt",
        })

        self.assertEqual(
            other.name,
            "unrelated_updated.txt",
        )