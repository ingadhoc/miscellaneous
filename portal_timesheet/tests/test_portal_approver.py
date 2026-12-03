from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPortalApprover(TransactionCase):
    def test_approver_cannot_become_portal(self):
        approver = new_test_user(self.env, login="approver", groups="base.group_user")
        self.env["hr.employee"].create({"name": "Employee", "timesheet_manager_id": approver.id})
        with self.assertRaises(ValidationError):
            approver.group_ids = self.env.ref("base.group_portal")
