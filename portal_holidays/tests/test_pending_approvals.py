from dateutil.relativedelta import relativedelta
from odoo import fields
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPendingApprovals(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        groups = "base.group_user,hr.group_hr_user"
        cls.old_approver = new_test_user(cls.env, login="old_approver", groups=groups)
        cls.new_approver = new_test_user(cls.env, login="new_approver", groups=groups)
        cls.employee_user = new_test_user(
            cls.env, login="employee_user", groups="hr_holidays.group_hr_holidays_employee"
        )
        cls.old_manager = cls.env["hr.employee"].create({"name": "Old Manager", "user_id": cls.old_approver.id})
        cls.new_manager = cls.env["hr.employee"].create({"name": "New Manager", "user_id": cls.new_approver.id})
        cls.employee = cls.env["hr.employee"].create(
            {
                "name": "Employee",
                "user_id": cls.employee_user.id,
                "parent_id": cls.old_manager.id,
                "leave_manager_id": cls.old_approver.id,
                "hr_responsible_id": cls.old_approver.id,
            }
        )
        cls.leave_type = cls._create_type("Approved by manager", "PENDING_MANAGER", "manager")
        allocation_type = cls._create_type(
            "Allocated by manager",
            "PENDING_ALLOCATION",
            "manager",
            requires_allocation=True,
            allocation_validation_type="manager",
        )
        cls.start = fields.Date.today() + relativedelta(weeks=2, weekday=0)
        cls.leave = cls._create_leave(cls.leave_type, cls.start)
        cls.allocation = cls.env["hr.leave.allocation"].create(
            {
                "employee_id": cls.employee.id,
                "work_entry_type_id": allocation_type.id,
                "number_of_days": 2,
                "date_from": fields.Date.today(),
            }
        )

    @classmethod
    def _create_type(cls, name, code, validation, **vals):
        return cls.env["hr.work.entry.type"].create(
            {
                "name": name,
                "code": code,
                "count_as": "absence",
                "requires_allocation": False,
                "request_unit": "day",
                "unit_of_measure": "day",
                "leave_validation_type": validation,
                **vals,
            }
        )

    @classmethod
    def _create_leave(cls, leave_type, start):
        # requested by the employee: a time off officer's request for someone else is approved at once
        leave = (
            cls.env["hr.leave"]
            .with_user(cls.employee_user)
            .create(
                {
                    "employee_id": cls.employee.id,
                    "work_entry_type_id": leave_type.id,
                    "request_date_from": start,
                    "request_date_to": start + relativedelta(days=1),
                }
            )
        )
        return leave.with_env(cls.env)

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

    def test_new_hr_responsible_gets_second_approval(self):
        both_type = self._create_type("Approved twice", "PENDING_BOTH", "both")
        leave = self._create_leave(both_type, self.start + relativedelta(weeks=1))
        leave.action_approve(check_state=False)
        self.assertEqual(leave.state, "validate1")
        self.assertEqual(leave.activity_ids.user_id, self.old_approver)
        self.employee.hr_responsible_id = self.new_approver
        self.assertEqual(leave.activity_ids.user_id, self.new_approver)
        self.assertEqual(len(leave.activity_ids), 1)

    def test_approved_request_gets_no_activity(self):
        self.leave.action_approve(check_state=False)
        self.assertEqual(self.leave.state, "validate")
        self.employee.leave_manager_id = self.new_approver
        self.assertFalse(self.leave.activity_ids)
