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
            template.with_context(
                dbname=self.env.cr.dbname,
                email_notification_force_header=True,
                email_notification_force_footer=True,
                email_notification_subtitles=[self.env._("Your Account"), user.name or ""],
                email_notification_subtitles_highlight_index=1,
                lang=user.lang,
                medium="portalinvite",
            ).send_mail(user.id, force_send=len(self) == 1, email_layout_xmlid="mail.mail_notification_layout")
