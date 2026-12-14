# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, models
from odoo.exceptions import AccessError


class AccountAnalyticLine(models.Model):
    _inherit = "account.analytic.line"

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

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su and self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            for vals in vals_list:
                employee = (
                    self.env["hr.employee"]
                    .sudo()
                    .browse(vals.get("employee_id") or self.env.context.get("default_employee_id"))
                )
                if employee and employee.user_id != self.env.user:
                    raise AccessError(self.env._("You can only log your own hours."))
                # hr_timesheet silently drops a task of another project, so check the input
                if vals.get("task_id") and vals.get("project_id"):
                    task = self.env["project.task"].sudo().browse(vals["task_id"])
                    if task.project_id.id != vals["project_id"]:
                        raise AccessError(self.env._("You can only log hours on a task of the same project."))
            # the superuser create skips the record rules and the business checks: run them as the user
            lines = super(AccountAnalyticLine, self.sudo()).create(vals_list).with_env(self.env)
            lines._check_portal_timesheet_owner()
            lines.check_access("write")
            lines._check_can_create()
            return lines
        return super().create(vals_list)

    def write(self, vals):
        res = super().write(vals)
        if not self.env.su and self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            # the record rules are only checked before the write
            self._check_portal_timesheet_owner()
            self.check_access("write")
            if any(line.task_id and line.task_id.sudo().project_id != line.project_id for line in self):
                raise AccessError(self.env._("You can only log hours on a task of the same project."))
        return res

    def _check_portal_timesheet_owner(self):
        user = self.env.user
        if any(line.user_id != user or line.employee_id.user_id != user for line in self.sudo()):
            raise AccessError(self.env._("You can only log your own hours."))
