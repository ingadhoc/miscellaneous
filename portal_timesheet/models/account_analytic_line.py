# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import AccessError
from odoo.fields import Domain


class AccountAnalyticLine(models.Model):
    _inherit = "account.analytic.line"

    def _domain_project_id(self):
        domain = super()._domain_project_id()
        if self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            # Sharing a project only adds collaborators, and invited users projects are offered to followers only.
            domain |= Domain(
                [
                    ("allow_timesheets", "=", True),
                    ("is_template", "=", False),
                    ("collaborator_ids.partner_id", "in", [self.env.user.partner_id.id]),
                ]
            )
        return domain

    project_id = fields.Many2one(domain=_domain_project_id)

    @api.model
    def _get_favorite_project_id(self, employee_id=False):
        # Esto lo bypasseamos porque desde v18 trae predeterminadamente un proyecto interno que el usuario no tiene acceso
        if self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            self = self.sudo()
        return super()._get_favorite_project_id(employee_id=employee_id)

    def _compute_readonly_timesheet(self):
        # let portal users with portal_timesheet access to change project in timesheets
        if self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            self.readonly_timesheet = False
        else:
            super()._compute_readonly_timesheet()

    @api.onchange("product_id", "product_uom_id", "unit_amount", "currency_id")
    def on_change_unit_amount(self):
        # It reads product costs, categories and accounts, which these users cannot read.
        if not self.env.su and self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            return super(AccountAnalyticLine, self.sudo()).on_change_unit_amount()
        return super().on_change_unit_amount()

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su and self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            # hr_timesheet rewrites employee/user on its own (a context default
            # employee becomes a matching user_id), and its project inverse
            # silently drops a task whose project differs from the line, so the
            # input must be validated before it, and the result after it, like
            # portal_holidays does for time off.
            for vals in vals_list:
                employee = self.env["hr.employee"].sudo().browse(
                    vals.get("employee_id") or self.env.context.get("default_employee_id")
                )
                if employee and employee.user_id != self.env.user:
                    raise AccessError(self.env._("You can only log your own hours."))
                if vals.get("task_id") and vals.get("project_id"):
                    task = self.env["project.task"].sudo().browse(vals["task_id"])
                    if task.project_id.id != vals["project_id"]:
                        raise AccessError(
                            self.env._("You can only log hours on a task of the same project.")
                        )
            # The create runs as superuser below, so the record rules are gone.
            # The line's own rules decide which hours the user may keep.
            lines = super(AccountAnalyticLine, self.sudo()).create(vals_list)
            if any(line.user_id != self.env.user for line in lines):
                raise AccessError(self.env._("You can only log your own hours."))
            if any(line.employee_id and line.employee_id.user_id != self.env.user for line in lines):
                raise AccessError(self.env._("You can only log your own hours."))
            lines.with_env(self.env).check_access("write")
            lines.with_env(self.env)._check_can_create()
            # a user-env recordset, like any normal create would return
            return lines.with_env(self.env)
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.su and self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            # same checks as an internal employee, before the superuser write skips them
            self._check_can_write(vals)
            res = super(AccountAnalyticLine, self.sudo()).write(vals)
            if any(line.user_id != self.env.user for line in self):
                raise AccessError(self.env._("You can only log your own hours."))
            if any(line.employee_id and line.employee_id.user_id != self.env.user for line in self):
                raise AccessError(self.env._("You can only log your own hours."))
            self.check_access("write")
            if any(line.task_id and line.task_id.sudo().project_id != line.project_id for line in self):
                # a task of a hidden project could hide under a visible project, but
                # a task the user cannot read in a followed project stays loggable
                raise AccessError(self.env._("You can only log hours on a task of the same project."))
            return res
        return super().write(vals)

    def unlink(self):
        # sale reads the sale order lines of the hours on delete, which these users cannot read.
        if not self.env.su and self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            self.check_access("unlink")
            # as superuser it would skip the check of validated timesheets
            self.check_if_allowed(delete=True)
            return super(AccountAnalyticLine, self.sudo()).unlink()
        return super().unlink()
