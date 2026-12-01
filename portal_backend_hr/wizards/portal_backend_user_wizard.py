##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from odoo import _, api, fields, models


class PortalBackendUserWizard(models.TransientModel):
    _name = "portal.backend.user.wizard"
    _description = "Create Portal Backend users from employees"

    line_ids = fields.One2many("portal.backend.user.wizard.line", "wizard_id", string="Employees")
    group_ids = fields.Many2many(
        "res.groups",
        string="Accesses",
        domain=lambda self: [("id", "in", self.env["res.users"]._portal_advanced_groups().ids)],
    )
    employee_count = fields.Integer(compute="_compute_summary")
    to_create_count = fields.Integer(compute="_compute_summary")
    # Shown instead of the lines when there is a single employee.
    employee_id = fields.Many2one("hr.employee", compute="_compute_summary")
    login = fields.Char(compute="_compute_summary")

    @api.depends("line_ids.skip_reason")
    def _compute_summary(self):
        for wizard in self:
            lines = wizard.line_ids
            wizard.employee_count = len(lines)
            wizard.to_create_count = len(lines.filtered(lambda line: not line.skip_reason))
            single = lines if len(lines) == 1 else lines.browse()
            wizard.employee_id = single.employee_id
            wizard.login = single.login

    def action_create_users(self):
        self.ensure_one()
        lines = self.line_ids.filtered(lambda line: not line.skip_reason)
        # Check again: something may have changed since the wizard was opened.
        reasons = lines.employee_id._portal_backend_user_skip_reasons()
        users = self.env["res.users"]
        for line in lines:
            if reasons[line.employee_id.id]:
                line.skip_reason = reasons[line.employee_id.id]
                continue
            users |= line.employee_id._create_portal_backend_user(self.group_ids)
        users._send_portal_backend_invitation()
        skipped = self.line_ids.filtered("skip_reason")
        message = _("%s Portal Backend user(s) created and invited.", len(users))
        if skipped:
            message += "\n" + _("Not created:") + "\n"
            message += "\n".join(f"{line.employee_id.name}: {line.skip_reason}" for line in skipped)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Portal Backend users"),
                "type": "warning" if skipped else "success",
                "message": message,
                "sticky": bool(skipped),
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }


class PortalBackendUserWizardLine(models.TransientModel):
    _name = "portal.backend.user.wizard.line"
    _description = "Employee of the Portal Backend users wizard"

    wizard_id = fields.Many2one("portal.backend.user.wizard", required=True, ondelete="cascade")
    employee_id = fields.Many2one("hr.employee", required=True, readonly=True)
    login = fields.Char(readonly=True)
    skip_reason = fields.Char(readonly=True)
    result = fields.Char(compute="_compute_result")

    @api.depends("skip_reason")
    def _compute_result(self):
        for line in self:
            line.result = line.skip_reason or _("Will be created")
