from odoo import models

APPROVAL_ACTIVITIES = {
    "hr.leave": [
        "hr_holidays.mail_act_leave_approval",
        "hr_holidays.mail_act_leave_second_approval",
    ],
    "hr.leave.allocation": [
        "hr_holidays.mail_act_leave_allocation_approval",
        "hr_holidays.mail_act_leave_allocation_second_approval",
    ],
}


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def write(self, vals):
        res = super().write(vals)
        if {"leave_manager_id", "parent_id", "hr_responsible_id"} & vals.keys():
            self._reassign_pending_approvals()
        return res

    def _reassign_pending_approvals(self):
        """Move the approval activities of the pending requests to whoever has to approve them now."""
        if self.env.context.get("mail_activity_automation_skip"):
            return
        for model, xmlids in APPROVAL_ACTIVITIES.items():
            activity_type_ids = [self.env.ref(xmlid).id for xmlid in xmlids]
            requests = (
                self.env[model]
                .sudo()
                .search([("employee_id", "in", self.ids), ("state", "in", ("confirm", "validate1"))])
            )
            outdated = requests.filtered(
                lambda r: r.activity_ids.filtered_domain([("activity_type_id", "in", activity_type_ids)]).user_id
                != r._get_responsible_for_approval()
            )
            if outdated:
                outdated.activity_unlink(xmlids, only_automated=False)
                outdated.activity_update()
