<<<<<<< HEAD
||||||| MERGE BASE
=======
##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, fields, models


class MailActivitySchedule(models.TransientModel):
    _name = "mail.activity.schedule"
    _inherit = ["mail.activity.schedule", "mail.activity.type.search.mixin"]

    quick_activity_ids = fields.Many2many(
        "mail.activity.type",
        compute="_compute_quick_activity_ids",
        help="IDs de los tipos de actividad más frecuentes para mostrar como badges.",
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

>>>>>>> FORWARD PORTED
