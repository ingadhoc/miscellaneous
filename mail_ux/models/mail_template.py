from markupsafe import Markup, escape
from odoo import _, api, fields, models

USAGE_NAMES_LIMIT = 5


class MailTemplate(models.Model):
    _inherit = "mail.template"

    usage_info = fields.Html(
        string="Used in",
        compute="_compute_usage_info",
        sanitize=False,
        help="Records of this database where the template is assigned: journals, receipt books, stages, "
        "activity types, automations and the other places that keep a template.",
    )

    @api.depends_context("uid", "allowed_company_ids")
    def _compute_usage_info(self):
        standard_ids = {
            res_id
            for res_id, xmlids in (self._get_external_ids() if self.ids else {}).items()
            if any(not xmlid.startswith(("__export__.", "__custom__.")) for xmlid in xmlids)
        }
        for template in self:
            if not template.id:
                template.usage_info = False
                continue
            usages = template._get_usages()
            if usages:
                items = Markup("").join(
                    Markup("<li><strong>%s</strong> (%s): %s</li>")
                    % (usage["model_name"], usage["field_name"], usage["records"])
                    for usage in usages
                )
                info = Markup("<ul class='mb-0'>%s</ul>") % items
            else:
                info = Markup("<p class='mb-0'>%s</p>") % _("Not assigned to any record.")
            if template.id in standard_ids:
                info += Markup("<p class='text-muted mb-0'>%s</p>") % _(
                    "This is a standard template: the send buttons of %(model)s may also propose it, "
                    "even where it is not assigned.",
                    model=template.model_id.name,
                )
            template.usage_info = info

    @api.model
    def _get_usage_fields(self):
        """Stored fields of regular models that point to mail.template."""
        usage_fields = (
            self.env["ir.model.fields"]
            .sudo()
            .search(
                [
                    ("relation", "=", self._name),
                    ("ttype", "in", ("many2one", "many2many")),
                    ("store", "=", True),
                ]
            )
        )
        return usage_fields.filtered(
            lambda f: f.model in self.env
            and not self.env[f.model]._transient
            and not self.env[f.model]._abstract
            and self.env[f.model]._auto
            and f.name in self.env[f.model]._fields
        )

    @api.model
    def _get_usage_settings_fields(self):
        """Settings fields that keep a template in a system parameter."""
        settings = self.env["res.config.settings"]
        return [
            field
            for field in settings._fields.values()
            if field.type == "many2one"
            and field.comodel_name == self._name
            and getattr(field, "config_parameter", False)
        ]

    def _get_usages(self):
        """Return where this template is assigned, one entry per model and field."""
        self.ensure_one()
        # every company of the user, not only the selected ones: a template is usually shared.
        # Archived companies are left out, as allowed_company_ids rejects them.
        env = self.with_context(allowed_company_ids=list(self.env.user._get_company_ids())).env
        usages = []
        for usage_field in self._get_usage_fields():
            Model = env[usage_field.model]
            if not Model.has_access("read"):
                continue
            domain = [(usage_field.name, "in", self.ids)]
            count = Model.search_count(domain)
            if not count:
                continue
            names = Model.search(domain, limit=USAGE_NAMES_LIMIT).mapped("display_name")
            usages.append(
                {
                    "model": usage_field.model,
                    "field": usage_field.name,
                    "model_name": usage_field.model_id.name,
                    "field_name": usage_field.field_description,
                    "count": count,
                    "records": self._format_usage_names(names, count),
                }
            )
        ICP = self.env["ir.config_parameter"].sudo()
        for field in self._get_usage_settings_fields():
            value = ICP.get_param(field.config_parameter)
            if value and value.isdigit() and int(value) == self.id:
                settings_field = self.env["ir.model.fields"]._get("res.config.settings", field.name)
                usages.append(
                    {
                        "model": "res.config.settings",
                        "field": field.name,
                        "model_name": _("Settings"),
                        "field_name": settings_field.field_description,
                        "count": 1,
                        "records": _("Settings"),
                    }
                )
        return usages

    @api.model
    def _format_usage_names(self, names, count):
        text = ", ".join(name or "" for name in names)
        if count > len(names):
            text = _("%(names)s and %(count)s more", names=text, count=count - len(names))
        return escape(text)
