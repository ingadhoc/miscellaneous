from odoo import api, models
from odoo.exceptions import ValidationError


class ResUsers(models.Model):
    _inherit = "res.users"

    def get_last_validated_timesheet_date(self):
        if not self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            return super().get_last_validated_timesheet_date()
        else:
            return self.sudo().employee_id.last_validated_timesheet_date

    @api.constrains("group_ids")
    def _check_portal_timesheet_manager(self):
        portal_users = self.filtered("share")
        if not portal_users:
            return
        employees = self.env["hr.employee"].sudo().search([("timesheet_manager_id", "in", portal_users.ids)])
        if employees:
            raise ValidationError(
                self.env._(
                    "A portal user cannot approve timesheets. Set another timesheet approver on: %(employees)s",
                    employees=", ".join(employees.mapped("name")),
                )
            )
