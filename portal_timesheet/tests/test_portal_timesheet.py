from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPortalTimesheet(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env["res.users"].with_context(no_reset_password=True)
        group = cls.env.ref("portal_timesheet.group_portal_backend_timesheet")
        cls.user = Users.create({"name": "pt_user", "login": "pt_user", "access_type": "portal_backend"})
        cls.user.group_ids = [(4, group.id)]
        cls.employee = cls.env["hr.employee"].create({"name": "pt_user", "user_id": cls.user.id})
        cls.other_user = Users.create({"name": "pt_other", "login": "pt_other", "access_type": "portal_backend"})
        cls.other_employee = cls.env["hr.employee"].create({"name": "pt_other", "user_id": cls.other_user.id})
        cls.project = cls.env["project.project"].create({"name": "Followed", "privacy_visibility": "portal"})
        cls.project.message_subscribe(partner_ids=cls.user.partner_id.ids)
        cls.other_project = cls.env["project.project"].create({"name": "Not followed", "privacy_visibility": "portal"})
        cls.other_task = cls.env["project.task"].create({"name": "Other task", "project_id": cls.other_project.id})

    def _create(self, **vals):
        Line = self.env["account.analytic.line"].with_user(self.user)
        return Line.create({"name": "Hours", "project_id": self.project.id, "unit_amount": 1, **vals})

    def test_portal_user_logs_own_hours(self):
        line = self._create()
        self.assertEqual(line.employee_id, self.employee)
        with self.subTest("on a task of the followed project they do not follow"):
            task = self.env["project.task"].create({"name": "Old", "project_id": self.project.id})
            self.assertEqual(self._create(task_id=task.id).task_id, task)
        with self.subTest("and edits them"):
            line.write({"unit_amount": 2})
            self.assertEqual(line.unit_amount, 2)

    def test_portal_user_cannot_log_hours_for_others(self):
        """The create runs as superuser, so it must check itself what the record rules would."""
        forged = {
            "another employee": {"employee_id": self.other_employee.id},
            "another user": {"user_id": self.other_user.id},
            "a project they cannot see": {"project_id": self.other_project.id},
            "a task of a project they cannot see": {"project_id": False, "task_id": self.other_task.id},
            "a hidden task under a followed project": {"task_id": self.other_task.id},
        }
        for case, vals in forged.items():
            with self.subTest(case), self.assertRaises(AccessError):
                self._create(**vals)
        with self.subTest("a default employee of another user"), self.assertRaises(AccessError):
            Line = self.env["account.analytic.line"].with_user(self.user)
            Line.with_context(default_employee_id=self.other_employee.id).create(
                {"name": "Hours", "project_id": self.project.id, "unit_amount": 1}
            )

    def test_portal_user_cannot_move_hours_to_others(self):
        """The record rules are only checked before the write."""
        moves = {
            "to another employee": {"employee_id": self.other_employee.id},
            "to a project they cannot see": {"project_id": self.other_project.id},
            "to a task they cannot see": {"task_id": self.other_task.id},
        }
        for case, vals in moves.items():
            line = self._create()
            with self.subTest(case), self.assertRaises(AccessError):
                line.write(vals)

    def test_portal_user_does_not_write_tasks(self):
        """Logging hours does not need it, and without project sharing no rule limits it to any task."""
        task = self.env["project.task"].create({"name": "Followed task", "project_id": self.project.id})
        for record in task | self.other_task:
            with self.subTest(task=record.name), self.assertRaises(AccessError):
                record.with_user(self.user).write({"name": "Renamed"})

    def test_portal_user_cannot_log_hours_in_a_validated_period(self):
        self.employee.sudo().last_validated_timesheet_date = fields.Date.today() - timedelta(days=2)
        with self.assertRaises(AccessError):
            self._create(date=fields.Date.today() - timedelta(days=10))
        self.assertTrue(self._create(date=fields.Date.today() - timedelta(days=1)))

    def test_portal_user_does_not_write_analytic_accounts(self):
        """Logging hours reads the analytic accounts, but never writes them."""
        plan = self.env["account.analytic.plan"].create({"name": "pt_plan"})
        account = self.env["account.analytic.account"].create({"name": "pt_account", "plan_id": plan.id})
        self.assertEqual(account.with_user(self.user).name, "pt_account")
        with self.assertRaises(AccessError):
            account.with_user(self.user).write({"name": "Renamed"})
