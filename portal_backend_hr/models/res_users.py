##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import models


class ResUsers(models.Model):
    _inherit = "res.users"

    def _send_portal_backend_invitation(self):
        """Send the portal invitation (not the internal user one), as the native portal wizard does."""
        template = self.env.ref("auth_signup.portal_set_password_email")
        for user in self:
            user.sudo().partner_id.signup_prepare()
            template.with_context(dbname=self.env.cr.dbname, lang=user.lang, medium="portalinvite").send_mail(
                user.id, force_send=len(self) == 1
            )
