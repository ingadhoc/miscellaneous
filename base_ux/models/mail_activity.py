##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, fields, models


class MailActivity(models.Model):
    _inherit = "mail.activity"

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
        """Las primeras N actividades por sequence del modelo, más el tipo ya seteado en la
        actividad. Incluir el tipo actual es necesario al editar una actividad existente o al
        elegir uno desde el buscador: si su tipo no está entre los N sugeridos, el badge de la
        selección vigente no se renderizaría y visualmente se perdería el valor."""
        ActivityType = self.env["mail.activity.type"]
        quick_types_by_model = {}
        for record in self:
            if record.res_model not in quick_types_by_model:
                quick_types_by_model[record.res_model] = ActivityType._get_quick_activity_types(record.res_model)
            record.quick_activity_ids = quick_types_by_model[record.res_model] | record.activity_type_id

    def _compute_activity_type_search_id(self):
        self.activity_type_search_id = False

    @api.onchange("activity_type_search_id")
    def _onchange_activity_type_search_id(self):
        if self.activity_type_search_id:
            self.activity_type_id = self.activity_type_search_id
            self.activity_type_search_id = False

    @api.onchange("activity_type_id")
    def _onchange_activity_type_id(self):
        """overrides original method: keep the activity description when
        changing the activity type, regardless of the activity type's description,
        and change the activity user only if the activity type has a default user"""
        note = self.note
        user = self.user_id
        super()._onchange_activity_type_id()
        if user and user != self.user_id and not self.activity_type_id.default_user_id:
            self.user_id = user
        if note != "<p><br></p>" and note != False and note != self.note:
            self.note = note
