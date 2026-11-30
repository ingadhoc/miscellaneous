##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, models


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.constrains("email", "share")
    def _check_email(self):
        # Keep allowing several emails on portal users, as before this Odoo check.
        return
