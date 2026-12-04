from odoo import api, models


class ResGroups(models.Model):
    _inherit = "res.groups"

    @api.constrains("user_ids")
    def _check_portal_timesheet_manager(self):
        self.env["res.users"]._raise_if_portal_timesheet_manager([("timesheet_manager_id.group_ids", "in", self.ids)])
