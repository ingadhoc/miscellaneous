##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, fields, models


class MailActivityTypeSearchMixin(models.AbstractModel):
    _name = "mail.activity.type.search.mixin"
    _description = "Activity Type Search Box"

    activity_type_search_id = fields.Many2one(
        "mail.activity.type",
        string="Search Activity Type",
        compute="_compute_activity_type_search_id",
        readonly=False,
        domain="['|', ('res_model', '=', False), ('res_model', '=', res_model)]",
        help="Search box for any activity type. It always starts empty, so typing is not "
        "appended to the name of the current type.",
    )

    def _compute_activity_type_search_id(self):
        self.activity_type_search_id = False

    @api.onchange("activity_type_search_id")
    def _onchange_activity_type_search_id(self):
        if self.activity_type_search_id:
            self.activity_type_id = self.activity_type_search_id
            self.activity_type_search_id = False
