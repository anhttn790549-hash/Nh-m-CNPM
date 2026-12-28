from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError


class TestBlockerConcurrency(TransactionCase):

    def setUp(self):
        super().setUp()

        self.project = self.env["project.project"].create({
            "name": "TEST-CONCURRENT-PROJECT",
        })

        self.task = self.env["project.task"].create({
            "name": "TEST-CONCURRENT-TASK",
            "project_id": self.project.id,
        })

    def test_01_sequential_version_conflict(self):
        initial_version = self.task.student_block_version

        self.task.action_update_student_blocker(
            expected_version=initial_version,
            blocked=True,
            reason="First update",
        )

        self.assertEqual(
            self.task.student_block_version,
            initial_version + 1,
        )

        with self.assertRaises(UserError):
            self.task.action_update_student_blocker(
                expected_version=initial_version,
                blocked=True,
                reason="Stale update",
            )

        self.assertEqual(
            self.task.student_block_reason,
            "First update",
        )