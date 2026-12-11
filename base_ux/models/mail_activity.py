##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, models
from odoo.tools import is_html_empty


class MailActivity(models.Model):
    _name = "mail.activity"
    _inherit = ["mail.activity", "mail.activity.type.search.mixin"]

<<<<<<< 6a283f6a62e57d2c2c4ae73bb4b6050aa11d5991
    @api.depends("activity_type_id")
    def _compute_note(self):
        """Keep the note already written when the activity type changes, regardless of
        the default note of the new activity type."""
        super(MailActivity, self.filtered(lambda a: is_html_empty(a.note)))._compute_note()
||||||| ccd8403d7353e0b858138081200649487a0c4232
    quick_activity_ids = fields.Many2many(
        "mail.activity.type",
        compute="_compute_quick_activity_ids",
        help="IDs de los tipos de actividad más frecuentes para mostrar como badges.",
    )

    @api.depends("activity_type_id")
    @api.depends_context("uid")
    def _compute_quick_activity_ids(self):
        """Las primeras N actividades por sequence, más el tipo ya seteado en la actividad.
        Incluir el tipo actual es necesario al editar una actividad existente: si su tipo no
        está entre los N sugeridos, el badge de la selección vigente no se renderizaría y
        visualmente se perdería el valor guardado."""
        quick_types = self.env["mail.activity.type"]._get_quick_activity_types()
        for record in self:
            record.quick_activity_ids = quick_types | record.activity_type_id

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
=======
    quick_activity_ids = fields.Many2many(
        "mail.activity.type",
        compute="_compute_quick_activity_ids",
        help="IDs de los tipos de actividad más frecuentes para mostrar como badges.",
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
>>>>>>> 8d31679b9d43fe5dc28b9b55bddc74f913927096
