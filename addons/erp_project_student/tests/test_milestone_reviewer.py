import base64

from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError, ValidationError


class TestMilestoneReviewer(TransactionCase):

    def setUp(self):
        super().setUp()

        # 1. Tao tai khoan reviewer
        self.reviewer = self.env["res.users"].create({
            "name": "MF04 Test Reviewer",
            "login": "mf04_reviewer_test@example.test",
            "group_ids": [
                (4, self.env.ref("base.group_system").id),
            ],
        })

        # 2. Tao project test
        self.project = self.env["project.project"].create({
            "name": "MF04 Reviewer Project",
        })

        # 3. Tao milestone test
        self.milestone = self.env["project.milestone"].create({
            "name": "MF04 Reviewer Milestone",
            "project_id": self.project.id,
        })

        # 4. Tao ho so nghiem thu
        self.acceptance = self.env[
            "student.milestone.acceptance"
        ].create({
            "name": "MF04 Reviewer Acceptance",
            "milestone_id": self.milestone.id,
            "acceptance_criteria": "Complete design",
            "evidence_description": "Design document",
            "evidence_version": "v1.0",
            "reviewer_id": self.reviewer.id,
        })

        # 5. Tao file minh chung
        attachment = self.env["ir.attachment"].create({
            "name": "reviewer_evidence.txt",
            "type": "binary",
            "datas": base64.b64encode(
                b"Reviewer evidence"
            ).decode("ascii"),
            "mimetype": "text/plain",
            "res_model": "student.milestone.acceptance",
            "res_id": self.acceptance.id,
        })

        # 6. Gan file vao ho so
        self.acceptance.write({
            "evidence_attachment_ids": [
                (4, attachment.id),
            ],
        })

    def _submit(self):
        self.acceptance.action_submit()

    def test_01_reviewer_can_accept(self):
        self._submit()

        self.acceptance.with_user(
            self.reviewer
        ).action_accept()

        self.assertEqual(
            self.acceptance.state,
            "accepted",
        )

        self.assertEqual(
            self.acceptance.reviewed_by_id,
            self.reviewer,
        )

        self.assertTrue(
            self.acceptance.reviewed_at,
        )

    def test_02_reviewer_can_return_with_reason(self):
        self._submit()

        self.acceptance.with_user(
            self.reviewer
        ).write({
            "review_note": "Missing required document",
        })

        self.acceptance.with_user(
            self.reviewer
        ).action_return()

        self.assertEqual(
            self.acceptance.state,
            "returned",
        )

    def test_03_return_requires_reason(self):
        self._submit()

        with self.assertRaises(ValidationError):
            self.acceptance.with_user(
                self.reviewer
            ).action_return()

    def test_04_creator_cannot_self_approve(self):
        self.acceptance.write({
            "reviewer_id": self.env.user.id,
        })

        self._submit()

        with self.assertRaises(AccessError):
            self.acceptance.action_accept()

    def test_05_cannot_accept_draft(self):
        with self.assertRaises(ValidationError):
            self.acceptance.with_user(
                self.reviewer
            ).action_accept()

    def test_06_cannot_accept_twice(self):
        self._submit()

        self.acceptance.with_user(
            self.reviewer
        ).action_accept()

        with self.assertRaises(ValidationError):
            self.acceptance.with_user(
                self.reviewer
            ).action_accept()

    def test_07_direct_state_change_rejected(self):
        self._submit()

        with self.assertRaises(ValidationError):
            self.acceptance.write({
                "state": "accepted",
            })

    def test_08_reviewer_cannot_modify_evidence(self):
        self._submit()

        with self.assertRaises(ValidationError):
            self.acceptance.with_user(
                self.reviewer
            ).write({
                "evidence_version": "v2.0",
            })

    def test_09_review_note_locked_after_decision(self):
        self._submit()

        self.acceptance.with_user(
            self.reviewer
        ).action_accept()

        with self.assertRaises(ValidationError):
            self.acceptance.with_user(
                self.reviewer
            ).write({
                "review_note": "Changed after approval",
            })