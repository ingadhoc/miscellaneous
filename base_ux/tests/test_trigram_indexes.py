##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
import psycopg2
from odoo.addons.base_ux.models.ir_model import index_drifted
from odoo.modules.db import FunctionStatus, has_unaccent
from odoo.tests.common import TransactionCase
from odoo.tools import sql

SIN_UNACCENT = "CREATE INDEX x ON public.t USING gin (((jsonb_path_query_array(name, '$.*'))::text) gin_trgm_ops)"
CON_UNACCENT = (
    "CREATE INDEX x ON public.t USING gin (unaccent((jsonb_path_query_array(name, '$.*'))::text) gin_trgm_ops)"
)


class TestTrigramIndexes(TransactionCase):
    def setUp(self):
        super().setUp()
        self.IrModel = self.env["ir.model"]

    def _enable_indexable_unaccent(self):
        """Put the database in the state the search assumes, inside the test transaction."""
        if has_unaccent(self.env.cr) == FunctionStatus.INDEXABLE:
            return True
        try:
            with self.env.cr.savepoint(flush=False):
                # a database user who owns neither is an ordinary answer here, not an
                # incident: logged as an error it turns the runbot build red
                self.env.cr.execute("CREATE EXTENSION IF NOT EXISTS unaccent", log_exceptions=False)
                self.env.cr.execute("ALTER FUNCTION unaccent(text) IMMUTABLE", log_exceptions=False)
        except psycopg2.Error:
            return False
        return True

    def _existing_index(self):
        """One trigram index Odoo manages that this database actually has."""
        for indexname, tablename, field in self.IrModel._trigram_indexes():
            if sql.index_definition(self.env.cr, indexname)[0]:
                return indexname, tablename, field
        return None, None, None

    def _plain_expression(self, field):
        """The column as a database created without unaccent indexes it."""
        expression = f'"{field.name}"'
        if field.translate:
            expression = f"""(jsonb_path_query_array({expression}, '$.*')::text)"""
        return expression

    def test_an_index_is_stale_when_it_disagrees_with_the_search(self):
        """The decision itself, on any database: the index has to say what the search says."""
        self.assertTrue(index_drifted(SIN_UNACCENT, True), "the search unaccents and the index does not")
        self.assertTrue(index_drifted(CON_UNACCENT, False), "the index unaccents and the search does not")
        self.assertFalse(index_drifted(CON_UNACCENT, True))
        self.assertFalse(index_drifted(SIN_UNACCENT, False))

    def test_repair_leaves_no_stale_index(self):
        self.IrModel._repair_trigram_indexes()
        self.assertFalse(
            [stale[0] for stale in self.IrModel._stale_trigram_indexes()],
            "after a repair every trigram index matches how the search is written",
        )

    def test_rebuilds_an_index_that_does_not_match_unaccent(self):
        if not self._enable_indexable_unaccent():
            self.skipTest("the database user cannot install an indexable unaccent")
        indexname, tablename, field = self._existing_index()
        self.assertTrue(indexname, "base_ux brings models with trigram indexes")

        # the index a database created without unaccent keeps forever
        sql.drop_index(self.env.cr, indexname, tablename)
        sql.create_index(self.env.cr, indexname, tablename, [f"{self._plain_expression(field)} gin_trgm_ops"], "gin")

        self.assertIn(
            indexname,
            [stale[0] for stale in self.IrModel._stale_trigram_indexes()],
            "an index without unaccent is stale once the search wraps the term in it",
        )
        self.assertIn(indexname, self.IrModel._repair_trigram_indexes())
        self.assertIn("unaccent(", sql.index_definition(self.env.cr, indexname)[0])
