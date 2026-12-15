from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPortalTimesheet(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        groups = (
            cls.env.ref("base.group_portal")
            | cls.env.ref("portal_backend.group_portal_backend")
            | cls.env.ref("portal_timesheet.group_portal_backend_timesheet")
        )
        cls.user = (
            cls.env["res.users"]
            .with_context(no_reset_password=True)
            .create({"name": "pt_user", "login": "pt_user", "groups_id": [Command.set(groups.ids)]})
        )
        cls.employee = cls.env["hr.employee"].create({"name": "pt_user", "user_id": cls.user.id})
        cls.project = cls.env["project.project"].create({"name": "Followed", "privacy_visibility": "portal"})
        cls.project.message_subscribe(partner_ids=cls.user.partner_id.ids)
        cls.task = cls.env["project.task"].create({"name": "Followed task", "project_id": cls.project.id})
        cls.task.message_subscribe(partner_ids=cls.user.partner_id.ids)
        other_project = cls.env["project.project"].create({"name": "Not followed", "privacy_visibility": "portal"})
        cls.other_task = cls.env["project.task"].create({"name": "Other task", "project_id": other_project.id})

    def test_portal_user_does_not_write_tasks(self):
        """Logging hours does not need it, and without project sharing no rule limits it to any task."""
        for task in self.task | self.other_task:
            with self.subTest(task=task.name), self.assertRaises(AccessError):
                task.with_user(self.user).write({"name": "Renamed"})

    def test_portal_user_reads_tasks_and_logs_hours(self):
        self.assertEqual(self.task.with_user(self.user).name, "Followed task")
        line = (
            self.env["account.analytic.line"]
            .with_user(self.user)
            .create({"name": "Hours", "project_id": self.project.id, "unit_amount": 1})
        )
        self.assertEqual(line.employee_id, self.employee)

    def test_portal_user_does_not_write_analytic_accounts(self):
        """Logging hours reads the analytic accounts, but never writes them."""
        plan = self.env["account.analytic.plan"].create({"name": "pt_plan"})
        account = self.env["account.analytic.account"].create({"name": "pt_account", "plan_id": plan.id})
        self.assertEqual(account.with_user(self.user).name, "pt_account")
        with self.assertRaises(AccessError):
            account.with_user(self.user).write({"name": "Renamed"})
