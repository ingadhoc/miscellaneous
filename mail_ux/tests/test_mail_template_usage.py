from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMailTemplateUsage(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        partner_model = cls.env["ir.model"]._get("res.partner")
        cls.template = cls.env["mail.template"].create({"name": "Used template", "model_id": partner_model.id})
        cls.unused_template = cls.env["mail.template"].create({"name": "Unused template", "model_id": partner_model.id})
        cls.activity_type = cls.env["mail.activity.type"].create(
            {"name": "Usage activity", "mail_template_ids": [(6, 0, cls.template.ids)]}
        )
        cls.server_action = cls.env["ir.actions.server"].create(
            {
                "name": "Usage action",
                "model_id": partner_model.id,
                "state": "mail_post",
                "mail_post_method": "email",
                "template_id": cls.template.id,
            }
        )

    def _usage(self, template, model):
        return next((usage for usage in template._get_usages() if usage["model"] == model), None)

    def test_usages_list_every_model_that_keeps_the_template(self):
        activity_usage = self._usage(self.template, "mail.activity.type")
        action_usage = self._usage(self.template, "ir.actions.server")
        self.assertEqual(activity_usage["count"], 1)
        self.assertEqual(activity_usage["records"], "Usage activity")
        self.assertEqual(action_usage["count"], 1)
        self.assertEqual(action_usage["records"], "Usage action")
        self.assertIn("Usage activity", self.template.usage_info)
        self.assertIn("Usage action", self.template.usage_info)

    def test_unused_template_says_it_is_not_assigned(self):
        self.assertEqual(self.unused_template._get_usages(), [])
        self.assertIn("Not assigned to any record.", self.unused_template.usage_info)

    def test_usage_names_are_capped(self):
        self.env["mail.activity.type"].create(
            [{"name": f"Extra activity {i}", "mail_template_ids": [(4, self.template.id)]} for i in range(6)]
        )
        activity_usage = self._usage(self.template, "mail.activity.type")
        self.assertEqual(activity_usage["count"], 7)
        self.assertTrue(activity_usage["records"].endswith("and 2 more"))

    def test_wizards_are_not_usages(self):
        usage_models = set(self.template._get_usage_fields().mapped("model"))
        self.assertNotIn("mail.compose.message", usage_models)
        self.assertNotIn("mail.composer.mixin", usage_models)

    def test_names_are_escaped(self):
        self.activity_type.name = "<b>bold</b>"
        self.template.invalidate_recordset(["usage_info"])
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", self.template.usage_info)

    def test_standard_template_warns_about_code_defaults(self):
        self.env["ir.model.data"].create(
            {"module": "mail_ux", "name": "test_usage_template", "model": "mail.template", "res_id": self.template.id}
        )
        self.template.invalidate_recordset(["usage_info"])
        self.assertIn("This is a standard template", self.template.usage_info)
        self.assertNotIn("This is a standard template", self.unused_template.usage_info)

    def test_archived_company_of_the_user_is_left_out(self):
        archived_company = self.env["res.company"].create({"name": "Archived usage company"})
        user = self.env["res.users"].create(
            {
                "name": "Usage user",
                "login": "usage_user",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, (self.env.company | archived_company).ids)],
                "groups_id": [(6, 0, self.env.ref("base.group_user").ids)],
            }
        )
        archived_company.active = False
        # any record rule evaluates company_ids, as the multi-company ones of journals do
        self.env["ir.rule"].create(
            {
                "name": "Usage multi-company rule",
                "model_id": self.env["ir.model"]._get_id("mail.activity.type"),
                "domain_force": "[(1, '=', 1)]",
            }
        )
        # "Review all templates" opens the templates with active_test disabled
        template = self.template.with_user(user).with_context(active_test=False)
        self.assertIn("Usage activity", template.usage_info)
