from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPortalApprover(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.approver = new_test_user(cls.env, login="approver", groups="base.group_user")
        cls.portal_group = cls.env.ref("base.group_portal")

    def test_approver_cannot_become_portal(self):
        self.env["hr.employee"].create({"name": "Employee", "leave_manager_id": self.approver.id})
        with self.assertRaisesRegex(ValidationError, "approver on: Employee"):
            self.approver.group_ids = self.portal_group

    def test_approver_cannot_become_portal_from_group(self):
        self.env["hr.employee"].create({"name": "Employee", "leave_manager_id": self.approver.id})
        # the approver group added by hr_holidays also makes the user internal
        self.env.ref("base.group_user").user_ids = [Command.unlink(self.approver.id)]
        with self.assertRaisesRegex(ValidationError, "approver on: Employee"):
            self.env.ref("hr_holidays.group_hr_holidays_responsible").user_ids = [Command.unlink(self.approver.id)]

    def test_non_approver_can_become_portal(self):
        self.approver.group_ids = self.portal_group
        self.assertTrue(self.approver.share)
