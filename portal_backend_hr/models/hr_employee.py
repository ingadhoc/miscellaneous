##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
from collections import Counter

from odoo import Command, _, models
from odoo.exceptions import UserError
from odoo.fields import Domain
from odoo.tools.mail import email_normalize


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _portal_backend_login(self):
        self.ensure_one()
        return email_normalize(self.work_email) or False

    def _portal_backend_user_skip_reasons(self):
        """Return {employee id: reason} with the reason an employee can't get a Portal Backend user, or False.

        Existing users are never converted nor linked: the employee, its work contact and its
        login must all be free.
        """
        logins = {employee.id: employee._portal_backend_login() for employee in self}
        login_count = Counter(login for login in logins.values() if login)
        # sudo + archived: a login is unique across companies and active states. Logins are not
        # lowercased by Odoo, so compare them case-insensitively.
        users = self.env["res.users"]
        if login_count:
            users = (
                users.sudo()
                .with_context(active_test=False)
                .search(Domain.OR([("login", "=ilike", login)] for login in login_count))
            )
        users_by_login = {user.login.lower(): user for user in users}
        reasons = {}
        for employee in self:
            login = logins[employee.id]
            contact_users = employee.work_contact_id.with_context(active_test=False).user_ids
            if employee.user_id:
                reason = _("It already has the user %s.", employee.user_id.name)
            elif not employee.work_email:
                reason = _("It has no work email.")
            elif not login:
                reason = _("Its work email is not valid.")
            elif contact_users:
                reason = _("Its work contact already has the user %s.", contact_users[0].name)
            elif login.lower() in users_by_login:
                reason = _("Its work email is already the login of the user %s.", users_by_login[login.lower()].name)
            elif login_count[login] > 1:
                reason = _("Another selected employee has the same work email.")
            else:
                reason = False
            reasons[employee.id] = reason
        return reasons

    def action_create_portal_backend_users(self):
        reasons = self._portal_backend_user_skip_reasons()
        if all(reasons.values()):
            raise UserError(
                _("The Portal Backend user can't be created.")
                + "\n"
                + "\n".join(f"{employee.name}: {reasons[employee.id]}" for employee in self)
            )
        # Default accesses come from the employees' company, or the current one if they mix companies.
        company = self.company_id if len(self.company_id) == 1 else self.env.company
        wizard = self.env["portal.backend.user.wizard"].create(
            {
                "group_ids": [Command.set(company.portal_backend_default_group_ids.ids)],
                "line_ids": [
                    Command.create(
                        {
                            "employee_id": employee.id,
                            "login": employee._portal_backend_login(),
                            "skip_reason": reasons[employee.id],
                        }
                    )
                    for employee in self
                ],
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Create Portal Backend User") if len(self) == 1 else _("Create Portal Backend Users"),
            "res_model": wizard._name,
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }

    def _create_portal_backend_user(self, groups):
        """Create the Portal Backend user of this employee, reusing its work contact and linking it."""
        self.ensure_one()
        vals = {
            "name": self.name,
            "login": self._portal_backend_login(),
            "company_id": self.company_id.id,
            "company_ids": [Command.set(self.company_id.ids)],
            "access_type": "portal_backend",
            "group_ids": [Command.set(groups.ids)],
            # Native hr hook: links the new user to this employee instead of creating another one.
            "create_employee_id": self.id,
        }
        if self.work_contact_id:
            vals["partner_id"] = self.work_contact_id.id
        else:
            vals["email"] = vals["login"]
        # The invitation is the portal one, sent by the caller; skip the internal signup email.
        return self.env["res.users"].with_context(no_reset_password=True).with_company(self.company_id).create(vals)
