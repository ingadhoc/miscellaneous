import base64
import csv
from datetime import date
from io import BytesIO, StringIO

import xlwt
from dateutil.relativedelta import relativedelta
from odoo import fields
from odoo.tests import TransactionCase, tagged
from openpyxl import Workbook

LIMIT_PARAM = "account_statement_import_sheet_file_bg.rows_per_file_limit"


@tagged("post_install", "-at_install")
class TestImportBg(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.today()
        suspense = cls.env["account.account"].create(
            {"code": "987654", "name": "Suspense", "account_type": "asset_current"}
        )
        cls.journal = cls.env["account.journal"].create(
            {"name": "Bank BG", "type": "bank", "code": "BKBG", "suspense_account_id": suspense.id}
        )
        # the header is the third line: a title and an empty line come before it
        cls.mapping = cls.env["account.statement.import.sheet.mapping"].create(
            {
                "name": "BG",
                "header_lines_skip_count": 3,
                "delimiter": "comma",
                "float_thousands_sep": "none",
                "float_decimal_sep": "dot",
                "timestamp_format": "%Y-%m-%d",
                "timestamp_column": "Date",
                "amount_type": "simple_value",
                "amount_column": "Amount",
                "description_column": "Label",
            }
        )
        cls.labels = [f"Line {i}" for i in range(1, 6)]
        cls.rows = [["Bank report"], [], ["Date", "Label", "Amount"]]
        cls.rows += [[str(cls.today - relativedelta(days=i)), label, "10.00"] for i, label in enumerate(cls.labels)]
        # a subtotal row without date, which no part should carry
        cls.rows.append(["", "Subtotal", "50.00"])

    def _file(self, kind):
        if kind == "csv":
            buffer = StringIO()
            csv.writer(buffer, delimiter=self.mapping._get_column_delimiter_character()).writerows(self.rows)
            return base64.b64encode(buffer.getvalue().encode())
        buffer = BytesIO()
        if kind == "xls":
            workbook = xlwt.Workbook()
            sheet = workbook.add_sheet("Statement")
            date_style = xlwt.easyxf(num_format_str="DD/MM/YYYY")
            for row_index, row in enumerate(self.rows):
                for col_index, value in enumerate(row):
                    style = date_style if isinstance(value, date) else xlwt.Style.default_style
                    sheet.write(row_index, col_index, value, style)
        else:
            workbook = Workbook()
            for row in self.rows:
                workbook.active.append(row)
        workbook.save(buffer)
        return base64.b64encode(buffer.getvalue())

    def _wizard(self, kind):
        return (
            self.env["account.statement.import"]
            .with_context(journal_id=self.journal.id)
            .create(
                {
                    "statement_filename": f"statement.{kind}",
                    "statement_file": self._file(kind),
                    "sheet_mapping_id": self.mapping.id,
                }
            )
        )

    def _jobs(self):
        return self.env["bg.job"].search([("model", "=", "account.statement.import")], order="id")

    def _run(self, job):
        """Run the job method the way bg.job.run does, without its commits."""
        context = dict(job.context_json or {}, bg_job=True, bg_job_id=job.id)
        kwargs = dict(job.kwargs_json)
        kwargs.pop("_record_ids", None)
        return getattr(self.env[job.model].with_context(**context), job.method)(**kwargs)

    def _statements(self):
        return self.env["account.bank.statement"].search([("journal_id", "=", self.journal.id)], order="id")

    def test_import_in_parts_chain(self):
        """With the row limit set, the file is split in parts imported by background jobs.

        Each job imports its part, written as xlsx, so the sheet parser reads the
        header from a (workbook, sheet) tuple. Covers the three formats: each part
        keeps the header rows, rows without date go to no part, one job per part,
        each statement named "Part i/n", and no line lost or repeated.
        """
        self.env["ir.config_parameter"].set_param(LIMIT_PARAM, "2")
        for kind in ("csv", "xlsx", "xls"):
            with self.subTest(kind=kind):
                self._jobs().unlink()
                self._statements().line_ids.unlink()
                self._statements().unlink()
                action = self._wizard(kind).import_file_button()
                self.assertEqual(action["tag"], "display_notification")
                jobs = self._jobs()
                self.assertEqual(
                    jobs.mapped("name"),
                    [f"account.statement.import.import_file_button - Part {i}/3" for i in (1, 2, 3)],
                )
                self.assertFalse(self._statements())
                for job in jobs:
                    message = self._run(job)
                    self.assertIn("The following bank statement has been created", message)
                self.assertEqual(
                    [name.rsplit(" - ", 1)[1] for name in self._statements().mapped("name")],
                    ["Part 1/3", "Part 2/3", "Part 3/3"],
                )
                self.assertEqual(sorted(self._statements().line_ids.mapped("payment_ref")), self.labels)
                self.assertEqual([len(st.line_ids) for st in self._statements()], [2, 2, 1])

    def test_import_xls_with_date_cells(self):
        """An xls whose dates are date cells, not text, keeps them through the split."""
        self.env["ir.config_parameter"].set_param(LIMIT_PARAM, "2")
        dates = [self.today - relativedelta(days=i) for i in range(len(self.labels))]
        self.rows = [["Bank report"], [], ["Date", "Label", "Amount"]]
        self.rows += [[day, label, 10.0] for day, label in zip(dates, self.labels)]
        self._wizard("xls").import_file_button()
        for job in self._jobs():
            self.assertIn("The following bank statement has been created", self._run(job))
        lines = self._statements().line_ids
        self.assertEqual({line.payment_ref: line.date for line in lines}, dict(zip(self.labels, dates)))
        self.assertEqual(lines.mapped("amount"), [10.0] * len(self.labels))
