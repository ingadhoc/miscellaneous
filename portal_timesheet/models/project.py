from odoo import fields, models


class Project(models.Model):
    _inherit = "project.project"

    total_timesheet_time = fields.Integer(
        groups="hr_timesheet.group_hr_timesheet_user, portal_timesheet.group_portal_backend_timesheet"
    )


class Task(models.Model):
    _inherit = "project.task"

    def _ensure_fields_are_accessible(self, fields, operation="read", check_group_user=True):
        # the timesheet views read task fields outside the portal ones; writes keep the portal check
        if operation == "read" and self.env.user.has_group("portal_timesheet.group_portal_backend_timesheet"):
            return
        super()._ensure_fields_are_accessible(fields, operation, check_group_user)
