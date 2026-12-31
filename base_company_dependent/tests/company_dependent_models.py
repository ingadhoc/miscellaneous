##############################################################################
#
#    Copyright (C) 2024  ADHOC SA  (http://www.adhoc.com.ar)
#    All Rights Reserved.
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
from odoo import fields, models


class CompanyDependentTester(models.Model):
    """Transient model registered only during the tests (added to the registry
    in setUpClass, rolled back by TransactionCase). Gives the suite a
    company_dependent Many2one so the protection can be tested without account,
    plus a Text and an Html one: no standard Odoo 19 model has them."""

    _name = "company.dependent.tester"
    _description = "Company Dependent Tester (tests only)"

    name = fields.Char()
    partner_id = fields.Many2one("res.partner", company_dependent=True)
    partner_regular_id = fields.Many2one("res.partner")
    currency_id = fields.Many2one("res.currency", company_dependent=True)
    note = fields.Text(company_dependent=True)
    body = fields.Html(company_dependent=True)
    company_id = fields.Many2one("res.company")
    company_color = fields.Char(related="company_id.primary_color", readonly=False)
    # A company_dependent value nobody is allowed to edit from the dialog.
    locked_code = fields.Char(company_dependent=True, readonly=True)
    # A company_dependent value restricted to a group, like credit_limit.
    secret_code = fields.Char(company_dependent=True, groups="base.group_system")
    # A Many2one whose comodel says its companies with company_ids.
    shared_target_id = fields.Many2one("company.dependent.shared.target", company_dependent=True)
    # Related chains the dialog cannot write once per company: one lands on a
    # single partner record, the other crosses a Many2many and falls back to
    # the origin record.
    partner_ref = fields.Char(related="partner_regular_id.ref", readonly=False)
    category_names = fields.Char(related="partner_regular_id.category_id.name", string="Category Names")


class CompanyDependentSharedTarget(models.Model):
    """Comodel that declares its companies with ``company_ids`` instead of
    ``company_id``, like ``account.account``: the dialog has to filter the
    Many2one by it just the same."""

    _name = "company.dependent.shared.target"
    _description = "Company Dependent Shared Target (tests only)"
    _check_company_domain = models.check_companies_domain_parent_of

    name = fields.Char()
    company_ids = fields.Many2many("res.company", required=True)


class CompanyDependentSettingsTester(models.TransientModel):
    """Transient model registered only during the tests. Mirrors a
    ``<setting company_dependent="1">`` block: a flag that cannot be managed
    per company next to several ``company_id.x`` related fields that can, like
    the inter-company block once its module is installed."""

    _name = "company.dependent.settings.tester"
    _description = "Company Dependent Settings Tester (tests only)"

    group_flag = fields.Boolean()
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)
    company_color = fields.Char(related="company_id.primary_color", readonly=False, string="Company Color")
    company_email = fields.Char(related="company_id.email", readonly=False, string="Company Email")
