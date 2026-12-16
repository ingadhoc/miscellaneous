##############################################################################
# For copyright and license notices, see __manifest__.py file in module root
# directory
##############################################################################
import logging

import psycopg2
from odoo import api, models
from odoo.modules.db import FunctionStatus, has_unaccent
from odoo.tools import sql

_logger = logging.getLogger(__name__)


def index_drifted(definition, wants_unaccent):
    """Whether an existing trigram index no longer matches how the search is written."""
    return ("unaccent(" in definition) != wants_unaccent


class IrModel(models.Model):
    _inherit = "ir.model"

    def init(self):
        super().init()
        self._make_unaccent_indexable()
        self._repair_trigram_indexes()

    @api.model
    def _make_unaccent_indexable(self):
        """Odoo marks `unaccent` immutable only while it creates the database, so a base
        that was restored, copied, or got the extension later keeps it stable. The search
        still wraps every ilike in `unaccent()`, and no trigram index can serve it."""
        cr = self.env.cr
        if has_unaccent(cr) != FunctionStatus.PRESENT:
            return False
        try:
            with cr.savepoint(flush=False):
                # not being the owner is an ordinary answer here, not an incident:
                # logged as an error it turns the runbot build red
                cr.execute("ALTER FUNCTION unaccent(text) IMMUTABLE", log_exceptions=False)
        except psycopg2.Error as error:
            # the function belongs to whoever created the extension
            _logger.info("Could not mark the unaccent function immutable: %s", error)
            return False
        _logger.info("Marked the unaccent function immutable, trigram indexes can use it again")
        return True

    @api.model
    def _trigram_index_expression(self, field):
        """The expression Odoo would index for this field on this database today."""
        expression = f'"{field.name}"'
        if field.translate:
            expression = f"""(jsonb_path_query_array({expression}, '$.*')::text)"""
        if has_unaccent(self.env.cr) == FunctionStatus.INDEXABLE:
            expression = f"unaccent({expression})"
        return expression

    @api.model
    def _trigram_indexes(self):
        """Every trigram index Odoo manages, as (index name, table, field)."""
        for model_name in self.env.registry:
            model = self.env[model_name]
            if not model._auto or model._abstract:
                continue
            for field in model._fields.values():
                if field.index == "trigram" and field.column_type and field.store:
                    yield sql.make_index_name(model._table, field.name), model._table, field

    @api.model
    def _stale_trigram_indexes(self):
        """The ones whose expression no longer matches how the search is written.

        Odoo rebuilds an index only when its access method changed, so the `unaccent()`
        wrapper of a trigram index is decided once, the day the index is born.
        """
        wants_unaccent = has_unaccent(self.env.cr) == FunctionStatus.INDEXABLE
        stale = []
        for indexname, tablename, field in self._trigram_indexes():
            definition = sql.index_definition(self.env.cr, indexname)[0]
            if not definition:
                continue
            if index_drifted(definition, wants_unaccent):
                stale.append((indexname, tablename, field))
        return stale

    @api.model
    def _repair_trigram_indexes(self):
        """Rebuild the stale ones, so an ilike search hits the index again."""
        cr = self.env.cr
        repaired = []
        for indexname, tablename, field in self._stale_trigram_indexes():
            expression = f"{self._trigram_index_expression(field)} gin_trgm_ops"
            sql.drop_index(cr, indexname, tablename)
            sql.create_index(cr, indexname, tablename, [expression], "gin")
            repaired.append(indexname)
        if repaired:
            _logger.info(
                "Rebuilt %s trigram index(es) that did not match the unaccent setting of this database: %s",
                len(repaired),
                ", ".join(repaired),
            )
        return repaired
