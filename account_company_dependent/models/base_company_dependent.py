from odoo import _, models


class BaseCompanyDependent(models.AbstractModel):
    _inherit = "base.company.dependent"

    def _get_company_value_warning(self, field, record, company):
        """A credit limit set for a company that does not use credit limits is
        stored but never read: Odoo hides the field and skips the check there."""
        warning = super()._get_company_value_warning(field, record, company)
        if warning or field.name != "credit_limit" or field.model_name != "res.partner":
            return warning
        if company.sudo().account_use_credit_limit:
            return None
        return _(
            "%s does not use credit limits, so this value will be ignored. "
            "Enable them in Accounting Settings of that company.",
            company.display_name,
        )
