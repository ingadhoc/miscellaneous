##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    portal_backend_default_group_ids = fields.Many2many(
        "res.groups",
        "res_company_portal_backend_default_group_rel",
        "company_id",
        "group_id",
        string="Default Portal Backend Accesses",
        domain=lambda self: [("id", "in", self.env["res.users"]._portal_advanced_groups().ids)],
        help="Advanced Portal accesses given to the Portal Backend users created from an employee.",
    )
