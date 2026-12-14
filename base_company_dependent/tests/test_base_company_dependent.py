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

from odoo.exceptions import AccessError, MissingError, UserError
from odoo.fields import Domain
from odoo.tests import TransactionCase, tagged

from .test_company_cross_check import TesterModelMixin

# Domain is available in Odoo 19+ (odoo.fields.Domain)


@tagged("-at_install", "post_install")
class TestBaseCompanyDependent(TesterModelMixin, TransactionCase):
    """Tests para el módulo base_company_dependent.

    Valida los helpers de lectura/escritura JSONB cruda, la resolución de
    valores company_dependent por compañía, y la exposición del atributo
    ``company_dependent`` en las vistas.

    Se usa ``res.partner.barcode`` (Char, company_dependent) como campo de
    prueba, ya que está disponible en el módulo ``base`` sin dependencias
    adicionales.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._register_test_model()
        cls._register_settings_test_model()
        cls.helper = cls.env["base.company.dependent"]

        # Dos compañías para probar valores multi-compañía
        cls.company_1 = cls.env.company
        cls.company_2 = cls.env["res.company"].create({"name": "Test Company 2"})

        # Un partner de prueba
        cls.partner = cls.env["res.partner"].create({"name": "CD Test Partner"})

        # Dar acceso al usuario a ambas compañías
        cls.env.user.company_ids = cls.company_1 | cls.company_2

    # ------------------------------------------------------------------
    # _get_raw_json / _write_raw_json
    # ------------------------------------------------------------------

    def test_get_raw_json_empty(self):
        """_get_raw_json devuelve {} cuando la columna JSONB es NULL o vacía."""
        raw = self.helper._get_raw_json("res_partner", "barcode", self.partner.id)
        self.assertIsInstance(raw, dict)

    def test_write_and_read_raw_json(self):
        """_write_raw_json persiste un dict JSONB que luego puede ser leído."""
        payload = {str(self.company_1.id): "BC-001"}
        self.helper._write_raw_json("res_partner", "barcode", self.partner.id, payload)

        raw = self.helper._get_raw_json("res_partner", "barcode", self.partner.id)
        self.assertEqual(raw.get(str(self.company_1.id)), "BC-001")

    def test_write_raw_json_multiple_companies(self):
        """_write_raw_json almacena claves por compañía independientemente."""
        payload = {
            str(self.company_1.id): "BC-C1",
            str(self.company_2.id): "BC-C2",
        }
        self.helper._write_raw_json("res_partner", "barcode", self.partner.id, payload)

        raw = self.helper._get_raw_json("res_partner", "barcode", self.partner.id)
        self.assertEqual(raw[str(self.company_1.id)], "BC-C1")
        self.assertEqual(raw[str(self.company_2.id)], "BC-C2")

    # ------------------------------------------------------------------
    # _resolve_m2o_display
    # ------------------------------------------------------------------

    def test_resolve_m2o_display_existing_record(self):
        """_resolve_m2o_display devuelve display_name para un registro existente."""
        result = self.helper._resolve_m2o_display("res.company", self.company_1.id)
        self.assertEqual(result, self.company_1.display_name)

    def test_resolve_m2o_display_false(self):
        """_resolve_m2o_display devuelve None si el ID es falsy."""
        self.assertIsNone(self.helper._resolve_m2o_display("res.company", False))
        self.assertIsNone(self.helper._resolve_m2o_display("res.company", 0))

    def test_resolve_m2o_display_nonexistent(self):
        """_resolve_m2o_display devuelve None si el registro no existe."""
        result = self.helper._resolve_m2o_display("res.company", 999999999)
        self.assertIsNone(result)

    # ------------------------------------------------------------------
    # _get_field_static_domain
    # ------------------------------------------------------------------

    def test_get_field_static_domain_no_domain(self):
        """Campos sin domain devuelven Domain.TRUE."""
        field = self.env["res.partner"]._fields["barcode"]
        model_obj = self.env["res.partner"]
        result = self.helper._get_field_static_domain(field, model_obj)
        self.assertEqual(result, Domain.TRUE)

    def test_get_field_static_domain_list(self):
        """Un domain tipo list se convierte en Domain correctamente."""

        class FakeField:
            domain = [("active", "=", True)]

        result = self.helper._get_field_static_domain(FakeField(), self.env["res.partner"])
        self.assertEqual(list(result), [("active", "=", True)])

    def test_get_field_static_domain_string(self):
        """Un domain tipo string se parsea con ast.literal_eval."""

        class FakeField:
            domain = "[('active', '=', True)]"

        result = self.helper._get_field_static_domain(FakeField(), self.env["res.partner"])
        self.assertEqual(list(result), [("active", "=", True)])

    def test_get_field_static_domain_callable(self):
        """Un domain tipo callable se invoca y se convierte."""

        class FakeField:
            domain = staticmethod(lambda model: [("name", "!=", False)])

        result = self.helper._get_field_static_domain(FakeField(), self.env["res.partner"])
        self.assertEqual(list(result), [("name", "!=", False)])

    def test_get_field_static_domain_empty_string(self):
        """Un domain string vacío devuelve Domain.TRUE."""

        class FakeField:
            domain = ""

        result = self.helper._get_field_static_domain(FakeField(), self.env["res.partner"])
        self.assertEqual(result, Domain.TRUE)

    def test_get_field_static_domain_callable_error(self):
        """Un callable que lanza excepción devuelve Domain.TRUE."""

        class FakeField:
            @staticmethod
            def domain(model):
                raise RuntimeError("boom")

        result = self.helper._get_field_static_domain(FakeField(), self.env["res.partner"])
        self.assertEqual(result, Domain.TRUE)

    # ------------------------------------------------------------------
    # get_company_dependent_values  (Char field: barcode)
    # ------------------------------------------------------------------

    def test_get_company_dependent_values_no_specific(self):
        """Sin valores específicos, todas las compañías muestran is_specific=False."""
        result = self.helper.with_user(self.env.user).get_company_dependent_values(
            "res.partner", self.partner.id, "barcode"
        )
        self.assertIn("values", result)
        self.assertIn("field_type", result)
        self.assertEqual(result["field_type"], "char")
        self.assertIsNone(result["comodel_name"])

        for row in result["values"]:
            self.assertFalse(row["is_specific"])
            self.assertIn("company_id", row)
            self.assertIn("company_name", row)

    def test_get_company_dependent_values_with_specific(self):
        """Después de asignar un valor específico por compañía, is_specific=True."""
        # Escribimos un barcode para company_1 usando raw JSON
        payload = {str(self.company_1.id): "BC-SPEC"}
        self.helper._write_raw_json("res_partner", "barcode", self.partner.id, payload)

        result = self.helper.with_user(self.env.user).get_company_dependent_values(
            "res.partner", self.partner.id, "barcode"
        )
        values_by_company = {v["company_id"]: v for v in result["values"]}

        self.assertTrue(values_by_company[self.company_1.id]["is_specific"])
        self.assertFalse(values_by_company[self.company_2.id]["is_specific"])

    def test_rows_carry_no_warning_by_default(self):
        """The base module has no reason to warn: the key travels empty so the
        dialog can rely on it, and a bridge module fills it in."""
        result = self.helper.get_company_dependent_values("res.partner", self.partner.id, "barcode")
        for row in result["values"]:
            self.assertIn("warning", row)
            self.assertFalse(row["warning"])

    def test_rows_carry_the_warning_of_the_hook(self):
        """What the hook returns for a company reaches that company's row."""
        helper = self.helper

        def _warning(field, record, company):
            return "no va" if company == self.company_2 else None

        self.patch(type(helper), "_get_company_value_warning", lambda s, f, r, c: _warning(f, r, c))
        result = helper.get_company_dependent_values("res.partner", self.partner.id, "barcode")
        warnings = {row["company_id"]: row["warning"] for row in result["values"]}
        self.assertFalse(warnings[self.company_1.id])
        self.assertEqual(warnings[self.company_2.id], "no va")

    def test_get_company_dependent_values_non_cd_field_raises(self):
        """Pedir valores de un campo no company_dependent lanza ValueError."""
        with self.assertRaises(ValueError):
            self.helper.get_company_dependent_values("res.partner", self.partner.id, "name")

    def test_get_company_dependent_values_nonexistent_field_raises(self):
        """Pedir un campo inexistente lanza ValueError."""
        with self.assertRaises(ValueError):
            self.helper.get_company_dependent_values("res.partner", self.partner.id, "campo_inventado")

    # ------------------------------------------------------------------
    # set_company_dependent_values  (Char field: barcode)
    # ------------------------------------------------------------------

    def test_set_company_dependent_values_explicit(self):
        """set_company_dependent_values escribe un valor explícito por compañía."""
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "BC-SET-1"},
        )

        raw = self.helper._get_raw_json("res_partner", "barcode", self.partner.id)
        self.assertEqual(raw.get(str(self.company_1.id)), "BC-SET-1")

    def test_set_company_dependent_values_multiple_companies(self):
        """set_company_dependent_values puede escribir varias compañías a la vez."""
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {
                str(self.company_1.id): "BC-M1",
                str(self.company_2.id): "BC-M2",
            },
        )

        # Verificar leyendo con with_company
        partner_c1 = self.partner.with_company(self.company_1)
        partner_c2 = self.partner.with_company(self.company_2)
        self.assertEqual(partner_c1.barcode, "BC-M1")
        self.assertEqual(partner_c2.barcode, "BC-M2")

    def test_set_company_dependent_values_false(self):
        """Asignar False guarda un vacío explícito (la clave existe en el JSON)."""
        # Primero fijamos un valor
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "BC-THEN-CLEAR"},
        )
        # Luego asignamos False
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): False},
        )

        partner_c1 = self.partner.with_company(self.company_1)
        self.assertFalse(partner_c1.barcode)

    def test_set_company_dependent_values_reset(self):
        """'RESET' elimina la clave del JSON (restaura al fallback)."""
        # Fijamos un valor primero
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "BC-RESET-ME"},
        )

        raw_before = self.helper._get_raw_json("res_partner", "barcode", self.partner.id)
        self.assertIn(str(self.company_1.id), raw_before)

        # RESET
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "RESET"},
        )

        raw_after = self.helper._get_raw_json("res_partner", "barcode", self.partner.id)
        self.assertNotIn(str(self.company_1.id), raw_after)

    def test_set_company_dependent_values_non_cd_field_raises(self):
        """Escribir en un campo no company_dependent lanza ValueError."""
        with self.assertRaises(ValueError):
            self.helper.set_company_dependent_values(
                "res.partner", self.partner.id, "name", {str(self.company_1.id): "X"}
            )

    def test_set_company_dependent_values_returns_true(self):
        """set_company_dependent_values retorna True en éxito."""
        result = self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "BC-RET"},
        )
        self.assertTrue(result)

    # ------------------------------------------------------------------
    # Text / Html fields  (tester model: note, body)
    # ------------------------------------------------------------------

    def test_text_value_roundtrips_per_company(self):
        """A Text field reads and writes one value per company, same as a Char."""
        tester = self.env[self.MODEL].create({"name": "CD Text"})
        self.helper.set_company_dependent_values(
            self.MODEL,
            tester.id,
            "note",
            {
                str(self.company_1.id): "nota uno\nsegunda línea",
                str(self.company_2.id): "nota dos",
            },
        )

        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "note")
        self.assertEqual(result["field_type"], "text")
        rows = {row["company_id"]: row for row in result["values"]}
        self.assertEqual(rows[self.company_1.id]["display_value"], "nota uno\nsegunda línea")
        self.assertEqual(rows[self.company_2.id]["display_value"], "nota dos")
        self.assertTrue(rows[self.company_1.id]["is_specific"])

    def test_html_value_roundtrips_per_company(self):
        """An Html field travels as plain source, not as Markup: the dialog
        edits it in a textarea and the payload goes out as JSON."""
        tester = self.env[self.MODEL].create({"name": "CD Html"})
        self.helper.set_company_dependent_values(
            self.MODEL,
            tester.id,
            "body",
            {str(self.company_1.id): "<p>uno</p>"},
        )

        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "body")
        self.assertEqual(result["field_type"], "html")
        rows = {row["company_id"]: row for row in result["values"]}
        self.assertEqual(rows[self.company_1.id]["display_value"], "<p>uno</p>")
        self.assertIs(type(rows[self.company_1.id]["display_value"]), str)
        self.assertTrue(rows[self.company_1.id]["is_specific"])
        self.assertFalse(rows[self.company_2.id]["is_specific"])

    def test_text_reset_restores_the_fallback(self):
        """RESET drops the company key, so the row goes back to the default."""
        tester = self.env[self.MODEL].create({"name": "CD Text reset"})
        self.helper.set_company_dependent_values(self.MODEL, tester.id, "note", {str(self.company_1.id): "temporal"})
        self.helper.set_company_dependent_values(self.MODEL, tester.id, "note", {str(self.company_1.id): "RESET"})

        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "note")
        rows = {row["company_id"]: row for row in result["values"]}
        self.assertFalse(rows[self.company_1.id]["is_specific"])

    def test_empty_html_value_does_not_become_the_string_none(self):
        """An empty value must stay empty: str(None) in the display would show
        up as literal text in the dialog's textarea."""
        tester = self.env[self.MODEL].create({"name": "CD Html empty"})
        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "body")
        for row in result["values"]:
            self.assertEqual(row["display_value"], "")

    # ------------------------------------------------------------------
    # get_company_dependent_meta
    # ------------------------------------------------------------------

    def test_get_company_dependent_meta_no_specific(self):
        """Sin valores específicos, meta indica is_specific=False para barcode."""
        meta = self.helper.get_company_dependent_meta("res.partner", self.partner.id)
        self.assertIn("barcode", meta)
        self.assertFalse(meta["barcode"])

    def test_get_company_dependent_meta_with_specific(self):
        """Con un valor específico, meta indica is_specific=True para barcode."""
        payload = {str(self.company_1.id): "BC-META"}
        self.helper._write_raw_json("res_partner", "barcode", self.partner.id, payload)

        meta = self.helper.with_user(self.env.user).get_company_dependent_meta("res.partner", self.partner.id)
        self.assertTrue(meta["barcode"])

    def test_get_company_dependent_meta_nonexistent_record(self):
        """Para un ID inexistente, meta retorna {}."""
        meta = self.helper.get_company_dependent_meta("res.partner", 999999999)
        self.assertEqual(meta, {})

    # ------------------------------------------------------------------
    # _get_field_domain_for_company
    # ------------------------------------------------------------------

    def test_get_field_domain_for_company_non_m2o_returns_empty(self):
        """Para un campo no Many2one (barcode es Char), devuelve []."""
        result = self.helper._get_field_domain_for_company("res.partner", "barcode", self.company_1.id)
        self.assertEqual(result, [])

    def test_get_field_domain_for_company_nonexistent_field(self):
        """Para un campo inexistente devuelve []."""
        result = self.helper._get_field_domain_for_company("res.partner", "campo_inventado", self.company_1.id)
        self.assertEqual(result, [])

    # ------------------------------------------------------------------
    # _get_view_field_attributes (ir_ui_view.py)
    # ------------------------------------------------------------------

    def test_company_dependent_in_view_field_attributes(self):
        """El atributo 'company_dependent' está incluido en los field attributes
        expuestos al frontend, validando el override de ir_ui_view.py."""
        attrs = self.env["res.partner"]._get_view_field_attributes()
        self.assertIn("company_dependent", attrs)

    def test_view_field_attributes_preserves_base(self):
        """El override no rompe los atributos base de Odoo."""
        attrs = self.env["res.partner"]._get_view_field_attributes()
        for base_attr in ["type", "string", "readonly", "required", "domain"]:
            self.assertIn(base_attr, attrs)

    # ------------------------------------------------------------------
    # Integración: round-trip lectura → escritura → lectura
    # ------------------------------------------------------------------

    def test_roundtrip_set_then_get(self):
        """Verificación integral: escribir con set_ y leer con get_ es consistente."""
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {
                str(self.company_1.id): "BC-RT1",
                str(self.company_2.id): "BC-RT2",
            },
        )

        result = self.helper.with_user(self.env.user).get_company_dependent_values(
            "res.partner", self.partner.id, "barcode"
        )
        values_by_company = {v["company_id"]: v for v in result["values"]}

        self.assertTrue(values_by_company[self.company_1.id]["is_specific"])
        self.assertTrue(values_by_company[self.company_2.id]["is_specific"])

    def test_roundtrip_set_reset_then_get(self):
        """Escribir, luego RESET, y verificar que is_specific vuelve a False."""
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "BC-TMP"},
        )
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "RESET"},
        )

        result = self.helper.with_user(self.env.user).get_company_dependent_values(
            "res.partner", self.partner.id, "barcode"
        )
        values_by_company = {v["company_id"]: v for v in result["values"]}
        self.assertFalse(values_by_company[self.company_1.id]["is_specific"])

    def test_access_check_on_get(self):
        """get_company_dependent_values verifica acceso de lectura al modelo."""
        # Usar un modelo válido no debería lanzar error
        self.helper.get_company_dependent_values("res.partner", self.partner.id, "barcode")
        # No se espera excepción; si check falla, el test falla

    def test_access_check_on_set(self):
        """set_company_dependent_values verifica acceso de escritura al modelo."""
        # Usar un modelo válido no debería lanzar error
        self.helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "BC-ACC"},
        )

    def test_access_check_on_meta(self):
        """get_company_dependent_meta verifica acceso de lectura al modelo."""
        self.helper.get_company_dependent_meta("res.partner", self.partner.id)

    # ------------------------------------------------------------------
    # ORM mode: fields related to company_id.* (as on res.config.settings)
    # ------------------------------------------------------------------

    def test_resolve_orm_target_company_related(self):
        """_resolve_orm_target maps `related='company_id.foo'` to res.company.foo
        for the current company — the path the widget uses on Setting views."""
        tester = self.env[self.MODEL].create({"company_id": self.company_1.id})
        target = self.helper._resolve_orm_target(self.MODEL, tester.id, "company_color")
        self.assertEqual(target, ("res.company", "primary_color", self.env.company.id))

    def test_set_values_orm_res_company_branch(self):
        """ORM-mode setter on a res.company target writes each company's own
        record directly (each company is its own record)."""
        result = self.helper._set_values_orm(
            "res.company",
            self.company_1.id,
            "primary_color",
            {str(self.company_1.id): "#111111", str(self.company_2.id): "#222222"},
        )
        self.assertEqual(self.company_1.primary_color, "#111111")
        self.assertEqual(self.company_2.primary_color, "#222222")
        self.assertCountEqual(result["saved"], [self.company_1.id, self.company_2.id])

    def test_set_values_orm_reset_not_supported(self):
        """A plain column has no default to go back to: RESET is skipped and
        the value is kept."""
        self.company_1.primary_color = "#111111"
        result = self.helper._set_values_orm(
            "res.company", self.company_1.id, "primary_color", {str(self.company_1.id): "RESET"}
        )
        self.assertFalse(result["saved"])
        self.assertEqual([s["id"] for s in result["skipped"]], [self.company_1.id])
        self.assertEqual(self.company_1.primary_color, "#111111")

    def test_get_values_orm_plain_column_cannot_reset(self):
        result = self.helper.get_company_dependent_values("res.company", self.company_1.id, "primary_color", mode="orm")
        self.assertFalse(result["can_reset"])

    def test_orm_refuses_transient_target(self):
        """A field that resolves to a transient record (e.g. a settings field
        that is not `company_id.x`) must fail instead of reporting a save that
        never persists."""
        wizard = self.env["base.language.install"].create({})
        with self.assertRaises(UserError):
            self.helper.get_company_dependent_values("base.language.install", wizard.id, "overwrite", mode="orm")
        with self.assertRaises(UserError):
            self.helper.set_company_dependent_values(
                "base.language.install", wizard.id, "overwrite", {str(self.company_1.id): True}, mode="orm"
            )

    def test_orm_refuses_missing_target(self):
        with self.assertRaises(MissingError):
            self.helper.set_company_dependent_values(
                "res.company", 999999999, "primary_color", {str(self.company_1.id): "#111111"}, mode="orm"
            )

    def test_check_orm_is_specific_non_cd_returns_false(self):
        """_check_orm_is_specific returns False for fields whose underlying
        target is a regular res.company column (not CD): there is no
        Specific/Default distinction to report."""
        tester = self.env[self.MODEL].create({"company_id": self.company_1.id})
        field = tester._fields["company_color"]
        self.assertFalse(self.helper._check_orm_is_specific(tester, field, self.env.company))

    # ------------------------------------------------------------------
    # Public RPC path: set_company_dependent_values(..., mode="orm")
    # Covers access control and accessible-companies filtering, since the
    # RPC entrypoint is the one a malicious client would invoke directly.
    # ------------------------------------------------------------------

    def test_public_orm_filters_inaccessible_companies(self):
        """A company_id outside env.companies must be skipped (not written)
        even if it appears in the values_dict — protects against crafted
        RPC payloads listing arbitrary company IDs."""
        forbidden = self.env["res.company"].create({"name": "CD Test Forbidden", "primary_color": "#000000"})
        helper = self.helper.with_context(allowed_company_ids=[self.company_1.id, self.company_2.id])
        result = helper.set_company_dependent_values(
            "res.company",
            self.company_1.id,
            "primary_color",
            {str(self.company_1.id): "#111111", str(forbidden.id): "#ffffff"},
            mode="orm",
        )
        self.assertIn(self.company_1.id, result["saved"])
        self.assertNotIn(forbidden.id, result["saved"])
        self.assertIn(forbidden.id, [s["id"] for s in result["skipped"]])
        self.assertEqual(forbidden.primary_color, "#000000")

    def test_public_orm_enforces_write_access(self):
        """The public RPC entrypoint must enforce write access on res_model
        before reaching the ORM branch — same guarantee as the JSON path."""
        portal_user = self.env["res.users"].create(
            {
                "name": "CD Portal User",
                "login": "cd_portal_user",
                "group_ids": [(6, 0, [self.env.ref("base.group_portal").id])],
            }
        )
        with self.assertRaises(AccessError):
            self.helper.with_user(portal_user).set_company_dependent_values(
                "res.company",
                self.company_1.id,
                "primary_color",
                {str(self.company_1.id): "#111111"},
                mode="orm",
            )

    # ------------------------------------------------------------------
    # resolve_manageable_fields / *_multi
    # ------------------------------------------------------------------

    SETTINGS_BLOCK = ["group_flag", "company_color", "company_email"]

    def _settings_record(self):
        return self.env[self.SETTINGS_MODEL].create({})

    def test_resolve_skips_unmanageable_first_field(self):
        """A <setting> block labels several fields and the per-company value is
        not always the first one. The resolver drops the flag and keeps the
        rest (the `Quotation Templates` case: the group flag, then `Default
        Template`)."""
        resolved = self.helper.resolve_manageable_fields(
            self.SETTINGS_MODEL, self._settings_record().id, ["group_flag", "company_color"]
        )
        self.assertEqual([f["field_name"] for f in resolved], ["company_color"])
        self.assertEqual(resolved[0]["field_string"], "Company Color")

    def test_resolve_keeps_every_manageable_field_in_view_order(self):
        """A block can hold more than one per-company field — the inter-company
        one holds four once its module is installed. All of them come back, in
        the order the view drew them, so the dialog can show a column each."""
        resolved = self.helper.resolve_manageable_fields(
            self.SETTINGS_MODEL, self._settings_record().id, self.SETTINGS_BLOCK
        )
        self.assertEqual([f["field_name"] for f in resolved], ["company_color", "company_email"])

    def test_resolve_none_usable(self):
        """With no usable candidate the resolver returns an empty list, and the
        settings block shows no icon at all instead of one that leads nowhere."""
        self.assertEqual(
            self.helper.resolve_manageable_fields(self.SETTINGS_MODEL, self._settings_record().id, ["group_flag"]),
            [],
        )

    def test_resolve_ignores_unknown_fields(self):
        """Candidates come from the rendered DOM, so a name that is not a field
        of the model must be skipped rather than raise."""
        resolved = self.helper.resolve_manageable_fields(
            self.SETTINGS_MODEL, self._settings_record().id, ["not_a_field", "company_color"]
        )
        self.assertEqual([f["field_name"] for f in resolved], ["company_color"])

    def test_resolve_empty_candidates(self):
        self.assertEqual(self.helper.resolve_manageable_fields(self.SETTINGS_MODEL, self._settings_record().id, []), [])

    def test_resolve_enforces_read_access(self):
        """The public entrypoint checks read on res_model before looking at any
        field, like the getters do. `ir.config_parameter` is used because the
        tester model is registered with a group-less ACL that everyone reads."""
        portal_user = self.env["res.users"].create(
            {
                "name": "CD Portal Resolver",
                "login": "cd_portal_resolver",
                "group_ids": [(6, 0, [self.env.ref("base.group_portal").id])],
            }
        )
        with self.assertRaises(AccessError):
            self.helper.with_user(portal_user).resolve_manageable_fields("ir.config_parameter", 1, ["value"])

    def test_values_multi_pairs_every_field_by_company(self):
        """The dialog draws one row per company and one column per field, so it
        gets the values already paired instead of joining them itself."""
        settings = self._settings_record()
        result = self.helper.get_company_dependent_values_multi(
            self.SETTINGS_MODEL, settings.id, ["company_color", "company_email"], mode="orm"
        )
        self.assertEqual([f["field_name"] for f in result["fields"]], ["company_color", "company_email"])
        self.assertEqual([f["field_type"] for f in result["fields"]], ["char", "char"])
        self.assertEqual(len(result["rows"]), len(self.env.companies))
        for row in result["rows"]:
            self.assertEqual(sorted(row["values"]), ["company_color", "company_email"])
            self.assertIn("is_specific", row["values"]["company_color"])

    def test_values_multi_matches_the_single_field_getter(self):
        """Reading a field through the multi getter must say exactly what the
        single one says: the dialog uses only the first and they cannot drift."""
        settings = self._settings_record()
        single = self.helper.get_company_dependent_values(self.SETTINGS_MODEL, settings.id, "company_color", mode="orm")
        multi = self.helper.get_company_dependent_values_multi(
            self.SETTINGS_MODEL, settings.id, ["company_color"], mode="orm"
        )
        self.assertEqual(multi["fields"][0]["field_type"], single["field_type"])
        self.assertEqual(multi["fields"][0]["can_reset"], single["can_reset"])
        self.assertEqual(
            [r["values"]["company_color"]["display_value"] for r in multi["rows"]],
            [v["display_value"] for v in single["values"]],
        )

    def test_set_values_multi_writes_every_field(self):
        """One Save in the dialog writes every column it changed."""
        settings = self._settings_record()
        result = self.helper.set_company_dependent_values_multi(
            self.SETTINGS_MODEL,
            settings.id,
            {
                "company_color": {str(self.company_1.id): "#111111"},
                "company_email": {str(self.company_2.id): "two@example.com"},
            },
            mode="orm",
        )
        self.assertEqual(result["company_color"]["saved"], [self.company_1.id])
        self.assertEqual(result["company_email"]["saved"], [self.company_2.id])
        self.assertEqual(self.company_1.primary_color, "#111111")
        self.assertEqual(self.company_2.email, "two@example.com")

    def test_set_values_multi_empty_payload(self):
        self.assertEqual(
            self.helper.set_company_dependent_values_multi(self.SETTINGS_MODEL, self._settings_record().id, {}), {}
        )

    def test_unmanageable_field_still_raises_on_open(self):
        """The guard that produces the `switch company` error stays in place
        for the fields that genuinely cannot be managed per company."""
        with self.assertRaises(UserError):
            self.helper.get_company_dependent_values(
                self.SETTINGS_MODEL, self._settings_record().id, "group_flag", mode="orm"
            )

    # ------------------------------------------------------------------
    # ORM mode only writes where writing once per company means something
    # ------------------------------------------------------------------

    def test_orm_refuses_related_through_a_plain_many2one(self):
        """A related that lands on a single partner record resolves to one
        target: the dialog would write it once per company and only the last
        one would survive."""
        partner = self.env["res.partner"].create({"name": "CD Ref Target"})
        tester = self.env[self.MODEL].create({"partner_regular_id": partner.id})
        with self.assertRaises(UserError):
            self.helper.get_company_dependent_values(self.MODEL, tester.id, "partner_ref", mode="orm")
        with self.assertRaises(UserError):
            self.helper.set_company_dependent_values(
                self.MODEL, tester.id, "partner_ref", {str(self.company_1.id): "x"}, mode="orm"
            )
        self.assertFalse(partner.ref)

    def test_orm_refuses_related_that_falls_back_to_the_origin(self):
        """A related whose chain crosses a Many2many cannot be traversed, so
        it falls back to the origin record — which is not company scoped."""
        tester = self.env[self.MODEL].create({})
        self.assertEqual(
            self.helper._resolve_orm_target(self.MODEL, tester.id, "category_names"),
            (self.MODEL, "category_names", tester.id),
        )
        with self.assertRaises(UserError):
            self.helper.get_company_dependent_values(self.MODEL, tester.id, "category_names", mode="orm")

    def test_orm_accepts_a_company_dependent_target(self):
        """The guard lets through what the dialog can really write: a target
        whose own field varies with the company."""
        self.assertTrue(self.helper._is_company_scoped_target("res.partner", "barcode"))
        self.assertTrue(self.helper._is_company_scoped_target("res.company", "primary_color"))
        self.assertFalse(self.helper._is_company_scoped_target("res.partner", "ref"))
        self.assertFalse(self.helper._is_company_scoped_target("res.partner", "no_such_field"))

    def test_resolve_manageable_skips_a_target_that_is_not_company_scoped(self):
        """The settings button asks before showing itself: a field the dialog
        would refuse to open must not come back as manageable."""
        tester = self.env[self.MODEL].create({})
        self.assertEqual(self.helper.resolve_manageable_fields(self.MODEL, tester.id, ["partner_ref"]), [])

    def test_orm_nonexistent_field_raises_value_error(self):
        """A field that does not exist is a ValueError on both paths, not the
        AttributeError the ORM one used to raise."""
        tester = self.env[self.MODEL].create({})
        with self.assertRaises(ValueError):
            self.helper.set_company_dependent_values(
                self.MODEL, tester.id, "no_such_field", {str(self.company_1.id): "x"}, mode="orm"
            )
        with self.assertRaises(ValueError):
            self.helper.get_company_dependent_values(self.MODEL, tester.id, "no_such_field", mode="orm")

    def test_orm_rows_are_never_specific(self):
        """A target with a native JSONB column is sent to the JSON path before
        the rows are built, so in ORM mode there is no specific value to
        report and the badge says Default."""
        settings = self._settings_record()
        result = self.helper.get_company_dependent_values(self.SETTINGS_MODEL, settings.id, "company_color", mode="orm")
        self.assertEqual([row["is_specific"] for row in result["values"]], [False] * len(result["values"]))

    # ------------------------------------------------------------------
    # Many2one domain: comodels that use company_ids
    # ------------------------------------------------------------------

    def test_company_domain_filters_a_comodel_with_company_ids(self):
        """``account.account`` and friends say their companies with
        ``company_ids``: asking only for ``company_id`` left them unfiltered
        and the dialog offered rows of another company."""
        target_1 = self.env[self.SHARED_TARGET_MODEL].create(
            {"name": "Shared One", "company_ids": [(6, 0, [self.company_1.id])]}
        )
        target_2 = self.env[self.SHARED_TARGET_MODEL].create(
            {"name": "Shared Two", "company_ids": [(6, 0, [self.company_2.id])]}
        )
        domain = self.helper._get_field_domain_for_company(self.MODEL, "shared_target_id", self.company_2.id)
        self.assertNotEqual(Domain(domain), Domain.TRUE)
        offered = self.env[self.SHARED_TARGET_MODEL].search(Domain(domain))
        self.assertIn(target_2, offered)
        self.assertNotIn(target_1, offered)

    def test_company_domain_is_true_without_any_company_field(self):
        """A comodel shared by every company has nothing to filter by."""
        self.assertEqual(self.helper._get_company_domain("res.currency", self.company_1), Domain.TRUE)

    def test_row_domain_of_a_company_ids_comodel(self):
        """The domain travels per row: each company's cell only offers its
        own records."""
        self.env[self.SHARED_TARGET_MODEL].create({"name": "Shared One", "company_ids": [(6, 0, [self.company_1.id])]})
        tester = self.env[self.MODEL].create({})
        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "shared_target_id")
        for row in result["values"]:
            self.assertTrue(row["domain"], "the cell of %s was offered every record" % row["company_name"])

    # ------------------------------------------------------------------
    # Readonly per company
    # ------------------------------------------------------------------

    def test_readonly_field_is_reported_and_refused(self):
        """A value the model declares readonly is shown but not written: the
        dialog draws the cell as text and the setter skips the company."""
        tester = self.env[self.MODEL].create({})
        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "locked_code")
        self.assertTrue(all(row["readonly"] for row in result["values"]))

        written = self.helper.set_company_dependent_values(
            self.MODEL, tester.id, "locked_code", {str(self.company_1.id): "nope"}
        )
        self.assertFalse(written["saved"])
        self.assertEqual([s["id"] for s in written["skipped"]], [self.company_1.id])
        self.assertFalse(self.helper._get_raw_json(self.env[self.MODEL]._table, "locked_code", tester.id))

    def test_editable_field_is_not_readonly(self):
        tester = self.env[self.MODEL].create({})
        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "partner_id")
        self.assertFalse(any(row["readonly"] for row in result["values"]))

    def test_readonly_hook_answers_per_company(self):
        """A bridge decides per company — a branch whose cost is the one of
        its parent — and the setter honours it for that company only."""
        helper = self.helper
        locked = self.company_2

        def _readonly(field, record, company):
            return company.id == locked.id

        self.patch(type(helper), "_is_company_value_readonly", lambda s, f, r, c: _readonly(f, r, c))
        result = helper.set_company_dependent_values(
            "res.partner",
            self.partner.id,
            "barcode",
            {str(self.company_1.id): "ONE", str(self.company_2.id): "TWO"},
        )
        self.assertEqual(result["saved"], [self.company_1.id])
        self.assertEqual([s["id"] for s in result["skipped"]], [self.company_2.id])
        self.assertEqual(self.partner.with_company(self.company_1).barcode, "ONE")
        self.assertNotEqual(self.partner.with_company(self.company_2).barcode, "TWO")

    # ------------------------------------------------------------------
    # Metadata: only the fields the view draws, and one call per screen
    # ------------------------------------------------------------------

    def test_meta_answers_only_the_fields_asked(self):
        """A list view draws a couple of columns: resolving every
        company_dependent field of the model is work nobody reads."""
        self.helper.set_company_dependent_values(
            "res.partner", self.partner.id, "barcode", {str(self.company_1.id): "BC"}
        )
        meta = self.helper.get_company_dependent_meta("res.partner", self.partner.id, ["barcode"])
        self.assertEqual(list(meta), ["barcode"])
        self.assertTrue(meta["barcode"])

    def test_meta_without_field_names_still_answers_every_field(self):
        meta = self.helper.get_company_dependent_meta("res.partner", self.partner.id)
        self.assertIn("barcode", meta)

    def test_meta_multi_answers_every_record_in_one_call(self):
        """The rows of a list ask together: one call, one query, one entry per
        record."""
        other = self.env["res.partner"].create({"name": "CD Test Partner 2"})
        self.helper.set_company_dependent_values("res.partner", other.id, "barcode", {str(self.company_1.id): "BC2"})
        meta = self.helper.get_company_dependent_meta_multi("res.partner", [self.partner.id, other.id], ["barcode"])
        self.assertEqual(sorted(meta), sorted([self.partner.id, other.id]))
        self.assertFalse(meta[self.partner.id]["barcode"])
        self.assertTrue(meta[other.id]["barcode"])

    def test_meta_multi_empty_ids(self):
        self.assertEqual(self.helper.get_company_dependent_meta_multi("res.partner", [], ["barcode"]), {})

    # ------------------------------------------------------------------
    # Field groups: the JSONB is read by SQL, which skips them
    # ------------------------------------------------------------------

    def test_values_and_meta_respect_the_groups_of_the_field(self):
        """A value restricted to a group, like ``credit_limit``, stays hidden
        from an internal user without it, per company and in the metadata."""
        tester = self.env[self.MODEL].create({"name": "CD Secret"})
        self.helper._write_raw_json(
            self.env[self.MODEL]._table, "secret_code", tester.id, {str(self.company_1.id): "S1"}
        )
        internal_user = self.env["res.users"].create(
            {
                "name": "CD Internal User",
                "login": "cd_internal_user",
                "group_ids": [(6, 0, [self.env.ref("base.group_user").id])],
                "company_ids": [(6, 0, (self.company_1 | self.company_2).ids)],
            }
        )
        helper = self.helper.with_user(internal_user)
        for mode in ("json", "orm"):
            with self.subTest(mode=mode), self.assertRaises(AccessError):
                helper.get_company_dependent_values(self.MODEL, tester.id, "secret_code", mode=mode)
        self.assertNotIn("secret_code", helper.get_company_dependent_meta(self.MODEL, tester.id))

        result = self.helper.get_company_dependent_values(self.MODEL, tester.id, "secret_code")
        rows = {row["company_id"]: row for row in result["values"]}
        self.assertEqual(rows[self.company_1.id]["display_value"], "S1")
