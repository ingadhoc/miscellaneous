from dateutil.relativedelta import relativedelta
from odoo import fields
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPendingApprovals(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.old_approver = new_test_user(cls.env, login="old_approver", groups="base.group_user")
        cls.new_approver = new_test_user(cls.env, login="new_approver", groups="base.group_user")
        cls.old_manager = cls.env["hr.employee"].create({"name": "Old Manager", "user_id": cls.old_approver.id})
        cls.new_manager = cls.env["hr.employee"].create({"name": "New Manager", "user_id": cls.new_approver.id})
        cls.employee = cls.env["hr.employee"].create(
            {"name": "Employee", "parent_id": cls.old_manager.id, "leave_manager_id": cls.old_approver.id}
        )
        leave_type = cls.env["hr.leave.type"].create(
            {"name": "Approved by manager", "requires_allocation": False, "leave_validation_type": "manager"}
        )
        allocation_type = cls.env["hr.leave.type"].create(
            {"name": "Allocated by manager", "allocation_validation_type": "manager"}
        )
        start = fields.Date.today() + relativedelta(weeks=2, weekday=0)
        cls.leave = cls.env["hr.leave"].create(
            {
                "employee_id": cls.employee.id,
                "holiday_status_id": leave_type.id,
                "request_date_from": start,
                "request_date_to": start + relativedelta(days=1),
            }
        )
        cls.allocation = cls.env["hr.leave.allocation"].create(
            {
                "employee_id": cls.employee.id,
                "holiday_status_id": allocation_type.id,
                "number_of_days": 2,
                "date_from": fields.Date.today(),
            }
        )

    def assertApprover(self, user):
        for request in (self.leave, self.allocation):
            with self.subTest(request=request._name):
                self.assertEqual(request.state, "confirm")
                self.assertEqual(request.activity_ids.user_id, user)
                self.assertEqual(len(request.activity_ids), 1)

    def test_new_approver_gets_pending_approvals(self):
        self.assertApprover(self.old_approver)
        self.employee.leave_manager_id = self.new_approver
        self.assertApprover(self.new_approver)

    def test_new_manager_gets_pending_approvals(self):
        # the approver follows the manager when it was the previous manager's user
        self.employee.parent_id = self.new_manager
        self.assertEqual(self.employee.leave_manager_id, self.new_approver)
        self.assertApprover(self.new_approver)

    def test_approved_request_gets_no_activity(self):
        self.leave.action_approve(check_state=False)
        self.assertEqual(self.leave.state, "validate")
        self.employee.leave_manager_id = self.new_approver
        self.assertFalse(self.leave.activity_ids)
