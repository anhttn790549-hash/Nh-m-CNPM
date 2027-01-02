from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase


class TestBlockerAccess(TransactionCase):

    def setUp(self):
        super().setUp()

        # Create a project for access-control testing.
        self.project = self.env["project.project"].create({
            "name": "TEST-ACCESS-PROJECT",
        })

        # Create a task belonging to the test project.
        self.task = self.env["project.task"].create({
            "name": "TEST-ACCESS-TASK",
            "project_id": self.project.id,
        })

        # Create an internal user without Project permissions.
        self.no_project_user = self.env["res.users"].create({
            "name": "Test No Project Access",
            "login": "test_no_project_access@example.test",
            "group_ids": [
                Command.set([
                    self.env.ref("base.group_user").id,
                ]),
            ],
        })

    def test_01_admin_can_update_blocker(self):
        """Administrator can update blocker through the server method."""

        version = self.task.student_block_version

        result = self.task.action_update_student_blocker(
            expected_version=version,
            blocked=True,
            reason="Admin access test",
        )

        self.assertTrue(result)
        self.assertTrue(self.task.student_blocked)

        self.assertEqual(
            self.task.student_block_reason,
            "Admin access test",
        )

        self.assertEqual(
            self.task.student_block_version,
            version + 1,
        )

    def test_02_user_without_project_write_is_denied(self):
        """User without task write access cannot update blocker."""

        task = self.task.with_user(self.no_project_user)

        self.assertFalse(
            task.has_access("write")
        )

        with self.assertRaises(AccessError):
            task.action_update_student_blocker(
                expected_version=0,
                blocked=True,
                reason="Unauthorized update",
            )

    def test_03_user_without_project_write_cannot_open_wizard(self):
        """User without task write access cannot open blocker wizard."""

        task = self.task.with_user(self.no_project_user)

        self.assertFalse(
            task.has_access("write")
        )

        with self.assertRaises(AccessError):
            task.action_open_student_blocker_wizard()

    def test_04_sudo_cannot_bypass_blocker_write_guard(self):
        """Direct blocker write must be rejected even with sudo."""

        task = self.task.sudo()
        initial_version = task.student_block_version

        with self.assertRaises(UserError):
            task.write({
                "student_blocked": True,
                "student_block_reason": "Sudo bypass attempt",
            })

        task.invalidate_recordset()

        self.assertFalse(task.student_blocked)
        self.assertEqual(
            task.student_block_version,
            initial_version,
        )

    def test_05_sudo_can_update_normal_task_field(self):
        """Sudo must not break ordinary task updates."""

        task = self.task.sudo()

        result = task.write({
            "name": "TEST-ACCESS-TASK-SUDO-UPDATED",
        })

        self.assertTrue(result)
        self.assertEqual(
            task.name,
            "TEST-ACCESS-TASK-SUDO-UPDATED",
        )