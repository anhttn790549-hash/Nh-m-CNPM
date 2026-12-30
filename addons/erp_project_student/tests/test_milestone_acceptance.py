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

    def test_01_acceptance_created_as_draft(self):
        self.assertEqual(
            self.acceptance.state,
            "draft",
        )

    def test_02_project_linked_to_milestone(self):
        self.assertEqual(
            self.acceptance.project_id,
            self.project,
        )

    def test_03_submit_without_evidence_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.acceptance.action_submit()

        self.assertEqual(
            self.acceptance.state,
            "draft",
        )

    def test_04_submit_without_version_is_rejected(self):
        self.acceptance.write({
            "evidence_description": "Tai lieu thiet ke",
        })

        with self.assertRaises(ValidationError):
            self.acceptance.action_submit()

        self.assertEqual(
            self.acceptance.state,
            "draft",
        )

    def test_05_submit_with_evidence_and_version(self):
        self.acceptance.write({
            "evidence_description": "Tai lieu thiet ke",
            "evidence_version": "v1.0",
        })

        self.acceptance.action_submit()

        self.assertEqual(
            self.acceptance.state,
            "submitted",
        )