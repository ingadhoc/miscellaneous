from odoo import api, models
from odoo.exceptions import ValidationError


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.constrains("group_ids")
    def _check_portal_leave_manager(self):
        portal_users = self.filtered("share")
        if portal_users:
            self._raise_if_portal_leave_manager([("leave_manager_id", "in", portal_users.ids)])

    @api.model
    def _raise_if_portal_leave_manager(self, domain):
        employees = self.env["hr.employee"].sudo().search(domain + [("leave_manager_id.share", "=", True)])
        if employees:
            raise ValidationError(
                self.env._(
                    "A portal user cannot approve time off. Set another time off approver on: %(employees)s",
                    employees=", ".join(employees.mapped("name")),
                )
            )
