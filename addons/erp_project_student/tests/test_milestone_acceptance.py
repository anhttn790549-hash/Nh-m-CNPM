import base64

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestMilestoneAcceptance(TransactionCase):

    def setUp(self):
        super().setUp()

        self.project = self.env["project.project"].create({
            "name": "TEST-MF04-PROJECT",
        })

        self.milestone = self.env["project.milestone"].create({
            "name": "TEST-MF04-MILESTONE",
            "project_id": self.project.id,
        })

        self.acceptance = self.env[
            "student.milestone.acceptance"
        ].create({
            "name": "TEST-MF04-ACCEPTANCE",
            "milestone_id": self.milestone.id,
            "acceptance_criteria": "Hoan thanh thiet ke",
        })

    def _create_evidence_attachment(self):
        attachment = self.env["ir.attachment"].create({
            "name": "mf04_test_evidence.txt",
            "type": "binary",
            "datas": base64.b64encode(
                b"MF04 test evidence version 1"
            ).decode("ascii"),
            "mimetype": "text/plain",
            "res_model": "student.milestone.acceptance",
            "res_id": self.acceptance.id,
        })

        self.acceptance.write({
            "evidence_attachment_ids": [(4, attachment.id)],
        })

        return attachment

    def _prepare_valid_acceptance(self):
        self.acceptance.write({
            "evidence_description": "Tai lieu thiet ke",
            "evidence_version": "v1.0",
        })
        self._create_evidence_attachment()

    def test_01_acceptance_created_as_draft(self):
        self.assertEqual(self.acceptance.state, "draft")

    def test_02_project_linked_to_milestone(self):
        self.assertEqual(
            self.acceptance.project_id,
            self.project,
        )

    def test_03_submit_without_evidence_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.acceptance.action_submit()

        self.assertEqual(self.acceptance.state, "draft")

    def test_04_submit_without_version_is_rejected(self):
        self.acceptance.write({
            "evidence_description": "Tai lieu thiet ke",
        })
        self._create_evidence_attachment()

        with self.assertRaises(ValidationError):
            self.acceptance.action_submit()

    def test_05_submit_without_attachment_is_rejected(self):
        self.acceptance.write({
            "evidence_description": "Tai lieu thiet ke",
            "evidence_version": "v1.0",
        })

        with self.assertRaises(ValidationError):
            self.acceptance.action_submit()

    def test_06_submit_with_attachment_is_allowed(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        self.assertEqual(self.acceptance.state, "submitted")

    def test_07_cannot_submit_twice(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        with self.assertRaises(ValidationError):
            self.acceptance.action_submit()

    def test_08_cannot_change_evidence_description(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "evidence_description": "Noi dung moi",
            })

    def test_09_cannot_change_evidence_version(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "evidence_version": "v2.0",
            })

    def test_10_cannot_remove_evidence_attachment(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "evidence_attachment_ids": [(5, 0, 0)],
            })

    def test_11_cannot_return_to_draft(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "state": "draft",
            })

    def test_12_direct_state_write_requires_evidence(self):
        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "state": "submitted",
            })

        self.assertEqual(self.acceptance.state, "draft")

    def test_13_draft_evidence_can_be_edited(self):
        self.acceptance.write({
            "evidence_description": "Ban nhap 1",
            "evidence_version": "v0.1",
        })

        self.acceptance.write({
            "evidence_description": "Ban nhap 2",
            "evidence_version": "v0.2",
        })

        self.assertEqual(
            self.acceptance.evidence_version,
            "v0.2",
        )

    def test_14_cannot_change_criteria_after_submit(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "acceptance_criteria": "Tieu chi moi",
            })

    def test_15_cannot_change_milestone_after_submit(self):
        self._prepare_valid_acceptance()
        self.acceptance.action_submit()

        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "milestone_id": self.milestone.id,
            })