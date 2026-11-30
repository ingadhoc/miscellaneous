##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    @api.constrains('email', 'share')
    def _check_email(self):
        # Several emails on portal users are still allowed up to 18.0.
        return
