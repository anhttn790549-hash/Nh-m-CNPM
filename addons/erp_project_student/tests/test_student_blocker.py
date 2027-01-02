from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError, ValidationError


class TestStudentBlocker(TransactionCase):

    def setUp(self):
        super().setUp()

        self.project = self.env["project.project"].create({
            "name": "TEST-AUTO-PROJECT",
        })

        self.task = self.env["project.task"].create({
            "name": "TEST-AUTO-TASK",
            "project_id": self.project.id,
        })

    def test_01_blocker_requires_reason(self):
        with self.assertRaises(ValidationError):
            self.task.action_update_student_blocker(
                expected_version=0,
                blocked=True,
                reason="",
            )

    def test_02_direct_orm_write_is_blocked(self):
        with self.assertRaises(UserError):
            self.task.write({
                "student_blocked": True,
                "student_block_reason": "Direct write test",
            })

    def test_03_wizard_updates_blocker(self):
        wizard = self.env["student.blocker.wizard"].create({
            "task_id": self.task.id,
            "expected_version": 0,
            "blocked": True,
            "reason": "Automated wizard test",
        })

        wizard.action_confirm()

        self.task.invalidate_recordset()

        self.assertTrue(self.task.student_blocked)
        self.assertEqual(
            self.task.student_block_reason,
            "Automated wizard test",
        )
        self.assertEqual(
            self.task.student_block_version,
            1,
        )

    def test_04_stale_version_is_rejected(self):
        self.task.action_update_student_blocker(
            expected_version=0,
            blocked=True,
            reason="First update",
        )

        with self.assertRaises(UserError):
            self.task.action_update_student_blocker(
                expected_version=0,
                blocked=True,
                reason="Stale update",
            )

        self.task.invalidate_recordset()

        self.assertEqual(
            self.task.student_block_reason,
            "First update",
        )
        self.assertEqual(
            self.task.student_block_version,
            1,
        )

    def test_05_native_task_write_still_works(self):
        self.task.write({
            "name": "TEST-AUTO-TASK-UPDATED",
        })

        self.assertEqual(
            self.task.name,
            "TEST-AUTO-TASK-UPDATED",
        )