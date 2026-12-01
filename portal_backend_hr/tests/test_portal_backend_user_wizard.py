##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from unittest.mock import patch

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPortalBackendUserWizard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group_user = cls.env.ref("base.group_user")
        cls.group_pb = cls.env.ref("portal_backend.group_portal_backend")
        privilege = cls.env["res.groups.privilege"].create(
            {"name": "Test Advanced", "category_id": cls.env.ref("portal_backend.category_portal_advanced").id}
        )
        cls.advanced = cls.env["res.groups"].create(
            {
                "name": "Portal Backend: Test",
                "privilege_id": privilege.id,
                "implied_ids": [Command.link(cls.group_pb.id)],
            }
        )
        cls.env.company.portal_backend_default_group_ids = [Command.set(cls.advanced.ids)]
        cls.Employee = cls.env["hr.employee"]

    def _employee(self, name, email):
        return self.Employee.create({"name": name, "work_email": email})

    def _run(self, employees):
        action = employees.action_create_portal_backend_users()
        wizard = self.env[action["res_model"]].browse(action["res_id"])
        wizard.action_create_users()
        return wizard

    def test_single_employee(self):
        employee = self._employee("Lucia Fernandez", "Lucia.Fernandez@example.com")
        contact = employee.work_contact_id
        template_model = type(self.env["mail.template"])
        with patch.object(template_model, "send_mail", autospec=True) as send_mail:
            wizard = self._run(employee)
        user = employee.user_id
        self.assertTrue(user)
        self.assertEqual(wizard.employee_id, employee)
        self.assertEqual(user.login, "lucia.fernandez@example.com")
        self.assertEqual(user.access_type, "portal_backend")
        self.assertTrue(user.share)
        self.assertNotIn(self.group_user, user.all_group_ids)
        self.assertIn(self.group_pb, user.all_group_ids)
        self.assertEqual(user.portal_advanced_group_ids, self.advanced)
        self.assertEqual(user.partner_id, contact)
        self.assertEqual(employee.work_contact_id, contact)
        self.assertEqual(self.Employee.search_count([("user_id", "=", user.id)]), 1)
        send_mail.assert_called_once()
        template, res_id = send_mail.call_args.args[:2]
        self.assertEqual(template, self.env.ref("auth_signup.portal_set_password_email"))
        self.assertEqual(res_id, user.id)

    def test_skip_reasons(self):
        ok = self._employee("Ok", "ok@example.com")
        no_email = self._employee("No Email", False)
        bad_email = self._employee("Bad Email", "not an email")
        internal = self.env["res.users"].create({"name": "Internal", "login": "Taken@Example.com"})
        with_user = self._employee("With User", "with_user@example.com")
        with_user.user_id = internal
        login_taken = self._employee("Login Taken", "taken@example.com")
        contact_with_user = self._employee("Contact With User", "contact@example.com")
        self.env["res.users"].create(
            {"login": "other_login", "partner_id": contact_with_user.work_contact_id.id, "access_type": "portal"}
        )
        dup_a = self._employee("Dup A", "dup@example.com")
        dup_b = self._employee("Dup B", "DUP@example.com")
        employees = ok | no_email | bad_email | with_user | login_taken | contact_with_user | dup_a | dup_b
        reasons = employees._portal_backend_user_skip_reasons()
        self.assertFalse(reasons[ok.id])
        for employee in employees - ok:
            self.assertTrue(reasons[employee.id], employee.name)

        wizard = self._run(employees)
        self.assertEqual(wizard.employee_count, 8)
        self.assertTrue(ok.user_id)
        self.assertEqual(ok.user_id.access_type, "portal_backend")
        self.assertEqual(with_user.user_id, internal)
        self.assertEqual(internal.access_type, "internal")
        self.assertFalse((no_email | bad_email | login_taken | contact_with_user | dup_a | dup_b).user_id)

    def test_all_blocked_raises(self):
        employee = self._employee("No Email", False)
        with self.assertRaises(UserError):
            employee.action_create_portal_backend_users()

    def test_recheck_on_confirm(self):
        """A login taken after the wizard was opened is skipped, not duplicated."""
        employee = self._employee("Late", "late@example.com")
        action = employee.action_create_portal_backend_users()
        self.env["res.users"].create({"name": "Late Other", "login": "late@example.com"})
        wizard = self.env[action["res_model"]].browse(action["res_id"])
        wizard.action_create_users()
        self.assertFalse(employee.user_id)
        self.assertTrue(wizard.line_ids.skip_reason)

    def test_action_restricted_to_user_managers(self):
        action = self.env.ref("portal_backend_hr.action_hr_employee_create_portal_backend_users")
        self.assertEqual(action.group_ids, self.env.ref("base.group_erp_manager"))
