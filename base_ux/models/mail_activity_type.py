<<<<<<< HEAD
||||||| MERGE BASE
=======
##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import api, models


class MailActivityType(models.Model):
    _inherit = "mail.activity.type"

    @api.model
    def _get_quick_activity_types(self, res_model=False):
        """Devuelve las primeras N actividades ordenadas por sequence, para mostrar
        como badges de acceso rápido. N sale del parámetro del sistema
        base_ux.activity_quick_badges (por defecto 5). Con res_model, solo los tipos
        genéricos o de ese modelo, igual que el dominio de activity_type_id."""
        limit_param = self.env["ir.config_parameter"].sudo().get_param("base_ux.activity_quick_badges", "5")
        domain = ["|", ("res_model", "=", False), ("res_model", "=", res_model)] if res_model else []
        return self.search(domain, order="sequence, id", limit=int(limit_param))

>>>>>>> FORWARD PORTED
