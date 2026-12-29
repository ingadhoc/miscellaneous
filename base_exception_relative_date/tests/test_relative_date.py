from datetime import date
from functools import partial

from freezegun import freeze_time
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import format_date


@tagged("post_install", "-at_install")
class TestRelativeDate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.tz = "UTC"
        # Any date field works: the rule only uses its name and label, and base always has one
        cls.date_field = cls.env["ir.model.fields"].search([("ttype", "=", "date")], limit=1)

    def _rule(self, **vals):
        # In memory, so the tests do not depend on which models offer exception rules
        return self.env["exception.rule"].new({"name": "Relative", "exception_type": "by_domain", **vals})

    def _date_rule(self, **vals):
        return self._rule(relative_date_field_id=self.date_field.id, **vals)

    def test_without_relative_date_keeps_domain(self):
        rule = self._rule(domain="[('id', '>', 0)]")
        self.assertEqual(rule._get_domain(), [("id", ">", 0)])
        self.assertFalse(rule.relative_date_preview)

    def test_relative_date_is_added_as_relative_string(self):
        rule = self._date_rule(relative_date_condition="older", relative_date_qty=10, relative_date_unit="d")
        name = self.date_field.name
        self.assertEqual(rule._get_domain(), [(name, "<", "today -10d")])
        rule.update({"domain": "[('id', '>', 0)]", "relative_date_condition": "recent", "relative_date_unit": "m"})
        self.assertEqual(rule._get_domain(), [("id", ">", 0), (name, ">=", "today -10m"), (name, "<", "today")])
        rule.update({"relative_date_condition": "upcoming", "relative_date_unit": "w"})
        self.assertEqual(rule._get_domain()[1:], [(name, ">=", "today +1d"), (name, "<", "today +10w +1d")])
        rule.relative_date_qty = 0
        self.assertEqual(rule._get_domain()[1:], [(name, ">=", "today"), (name, "<", "today +1d")])
        rule.update({"relative_date_condition": "later", "relative_date_qty": 0})
        self.assertEqual(rule._get_domain()[1:], [(name, ">=", "today +1d")])
        rule.relative_date_condition = False
        self.assertEqual(rule._get_domain(), [("id", ">", 0)])
        self.assertFalse(rule.relative_date_preview)
        with self.assertRaises(ValidationError):
            rule._check_relative_date()

    @freeze_time("2026-12-21 12:00:00")
    def test_preview_shows_the_dates_of_today(self):
        rule = self._date_rule(relative_date_condition="older", relative_date_qty=10, relative_date_unit="d")
        label = self.date_field.field_description
        fmt = partial(format_date, self.env)
        self.assertEqual(rule.relative_date_preview, f"{label} up to {fmt(date(2026, 12, 10))}")
        rule.relative_date_condition = "recent"
        self.assertEqual(
            rule.relative_date_preview, f"{label} from {fmt(date(2026, 12, 11))} to {fmt(date(2026, 12, 20))}"
        )
        rule.relative_date_condition = "upcoming"
        self.assertEqual(
            rule.relative_date_preview, f"{label} from {fmt(date(2026, 12, 22))} to {fmt(date(2026, 12, 31))}"
        )
        rule.update({"relative_date_condition": "later", "relative_date_unit": "w", "relative_date_qty": 1})
        self.assertEqual(rule.relative_date_preview, f"{label} from {fmt(date(2026, 12, 29))} on")

    def test_invalid_amounts_are_rejected_and_warned(self):
        for qty, unit in ((-5, "d"), (5000, "y"), (2147483647, "d")):
            rule = self._date_rule(relative_date_condition="older", relative_date_qty=qty, relative_date_unit=unit)
            self.assertEqual(rule._get_domain(), [], qty)
            self.assertFalse(rule.relative_date_preview, qty)
            self.assertIn("warning", rule._onchange_relative_date(), qty)
            with self.assertRaises(ValidationError):
                rule._check_relative_date()
        rule = self._date_rule(relative_date_condition="older", relative_date_qty=1000, relative_date_unit="y")
        self.assertTrue(rule._get_domain())
        self.assertFalse(rule._onchange_relative_date())

    def test_date_field_must_belong_to_the_rule_model(self):
        models = [m for m in dict(self.env["exception.rule"]._fields["model"].selection) if m != self.date_field.model]
        if not models:
            self.skipTest("No model offers exception rules")
        rule = self._date_rule(relative_date_condition="older", relative_date_qty=10, relative_date_unit="d")
        rule.model = models[0]
        self.assertEqual(rule._get_domain(), [])
        with self.assertRaises(ValidationError):
            rule._check_relative_date()
        rule._onchange_model_relative_date()
        self.assertFalse(rule.relative_date_field_id)

    def test_changing_to_by_domain_fills_the_domain(self):
        rule = self._rule(domain=False, exception_type="by_py_code")
        rule._onchange_exception_type_domain()
        self.assertFalse(rule.domain)
        rule.exception_type = "by_domain"
        rule._onchange_exception_type_domain()
        self.assertEqual(rule._get_domain(), [])

    def test_hidden_amount_is_not_validated(self):
        rule = self._date_rule(relative_date_condition="older", relative_date_qty=-5, relative_date_unit="d")
        rule.exception_type = "by_py_code"
        rule._check_relative_date()
        rule.exception_type = "by_domain"
        with self.assertRaises(ValidationError):
            rule._check_relative_date()
        rule.relative_date_field_id = False
        rule._check_relative_date()
        self.assertFalse(rule._onchange_relative_date())
