from odoo import api, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    @api.constrains("timesheet_manager_id")
    def _check_portal_timesheet_manager(self):
        self.env["res.users"]._raise_if_portal_timesheet_manager([("id", "in", self.ids)])
