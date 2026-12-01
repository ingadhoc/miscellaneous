##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, fields, models


class MailActivitySchedule(models.TransientModel):
    _inherit = "mail.activity.schedule"

    quick_activity_ids = fields.Many2many(
        "mail.activity.type",
        compute="_compute_quick_activity_ids",
        help="IDs de los tipos de actividad más frecuentes para mostrar como badges.",
    )
    activity_type_search_id = fields.Many2one(
        "mail.activity.type",
        string="Search Activity Type",
        compute="_compute_activity_type_search_id",
        readonly=False,
        domain="['|', ('res_model', '=', False), ('res_model', '=', res_model)]",
        help="Search box for any activity type. It always starts empty, so typing is not "
        "appended to the name of the current type.",
    )

    @api.depends("activity_type_id", "res_model")
    @api.depends_context("uid")
    def _compute_quick_activity_ids(self):
        """Las primeras N actividades por sequence del modelo, más el tipo elegido: si se
        eligió desde el buscador uno que no está entre los N, su badge tiene que aparecer
        para que se vea la selección."""
        ActivityType = self.env["mail.activity.type"]
        for record in self:
            quick_types = ActivityType._get_quick_activity_types(record.res_model)
            record.quick_activity_ids = quick_types | record.activity_type_id

    def _compute_activity_type_search_id(self):
        self.activity_type_search_id = False

    @api.onchange("activity_type_search_id")
    def _onchange_activity_type_search_id(self):
        if self.activity_type_search_id:
            self.activity_type_id = self.activity_type_search_id
            self.activity_type_search_id = False
