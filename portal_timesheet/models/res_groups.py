from odoo import models


class ResGroups(models.Model):
    _inherit = "res.groups"

    def write(self, vals):
        if "user_ids" not in vals:
            return super().write(vals)
        users_before = self.user_ids
        res = super().write(vals)
        # only the users that joined or left these groups
        users_after = self.user_ids
        ((users_before | users_after) - (users_before & users_after))._check_portal_timesheet_manager()
        return res
