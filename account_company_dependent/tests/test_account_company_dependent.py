from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestAccountCompanyDependent(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.helper = cls.env["base.company.dependent"]
        cls.with_limits = cls.env["res.company"].create(
            {"name": "CD Uses Credit Limits", "account_use_credit_limit": True}
        )
        cls.without_limits = cls.env["res.company"].create(
            {"name": "CD No Credit Limits", "account_use_credit_limit": False}
        )
        cls.partner = cls.env["res.partner"].create({"name": "CD Credit Partner"})

    @property
    def credit_limit_field(self):
        """A Field is a descriptor: holding it as a class attribute would make
        Python resolve it instead of returning it."""
        return self.env["res.partner"]._fields["credit_limit"]

    def test_warns_company_without_credit_limits(self):
        warning = self.helper._get_company_value_warning(
            self.credit_limit_field, self.env["res.partner"], self.without_limits
        )
        self.assertIn(self.without_limits.display_name, warning)

    def test_no_warning_when_company_uses_credit_limits(self):
        warning = self.helper._get_company_value_warning(
            self.credit_limit_field, self.env["res.partner"], self.with_limits
        )
        self.assertFalse(warning)

    def test_no_warning_on_another_field(self):
        """Only the credit limit depends on that setting."""
        field = self.env["res.partner"]._fields["property_account_receivable_id"]
        warning = self.helper._get_company_value_warning(field, self.env["res.partner"], self.without_limits)
        self.assertFalse(warning)

    def test_dialog_rows_carry_the_warning(self):
        """The dialog gets the warning in the row of the company that ignores
        the value, and nothing in the one that uses it."""
        companies = self.with_limits | self.without_limits
        result = (
            self.helper.with_context(allowed_company_ids=companies.ids)
            .with_company(self.with_limits)
            .get_company_dependent_values("res.partner", self.partner.id, "credit_limit")
        )
        warnings = {row["company_id"]: row["warning"] for row in result["values"]}
        self.assertFalse(warnings[self.with_limits.id])
        self.assertIn(self.without_limits.display_name, warnings[self.without_limits.id])

    def test_warning_does_not_block_the_save(self):
        """The value is still stored: the dialog warns, it does not refuse."""
        self.helper.set_company_dependent_values(
            "res.partner", self.partner.id, "credit_limit", {str(self.without_limits.id): 500.0}
        )
        self.assertEqual(self.partner.with_company(self.without_limits).credit_limit, 500.0)
