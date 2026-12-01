##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    portal_backend_default_group_ids = fields.Many2many(
        related="company_id.portal_backend_default_group_ids",
        readonly=False,
        domain=lambda self: [("id", "in", self.env["res.users"]._portal_advanced_groups().ids)],
    )
