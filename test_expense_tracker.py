"""Tests for the Day 9 Expense Tracker CLI (CSV). Stdlib only — no network."""

import csv
import os
import subprocess
import sys
import tempfile
import unittest

from expense_tracker import (
    add_expense,
    delete_expense,
    read_expenses,
    summary_by_category,
    summary_by_month,
    total_spent,
    validate_amount,
    validate_category,
    validate_date,
)


class TestValidation(unittest.TestCase):
    def test_valid_date_accepted(self):
        self.assertEqual(validate_date("2026-11-12"), "2026-11-12")

    def test_bad_date_format_rejected(self):
        for bad in ["12-11-2026", "2026/11/12", "2026-13-01", "2026-02-30", "", "tomorrow"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_date(bad)

    def test_non_string_date_rejected(self):
        with self.assertRaises(ValueError):
            validate_date(20261112)

    def test_valid_amounts(self):
        self.assertEqual(validate_amount(450), 450.0)
        self.assertEqual(validate_amount("99.99"), 99.99)
        self.assertEqual(validate_amount("0.5"), 0.5)

    def test_bad_amounts_rejected(self):
        for bad in [0, -10, "-5", "abc", None, ""]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_amount(bad)

    def test_category_stripped_and_empty_rejected(self):
        self.assertEqual(validate_category("  food  "), "food")
        for bad in ["", "   ", None, 123]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_category(bad)


class TestAddAndRead(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "expenses.csv")

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_creates_csv_with_header(self):
        add_expense(self.path, "2026-11-12", "food", 450, "lunch")
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(f.readline().strip(), "date,category,amount,description")

    def test_add_returns_row_with_float_amount(self):
        row = add_expense(self.path, "2026-11-12", "food", 450, "lunch")
        self.assertEqual(row, {"date": "2026-11-12", "category": "food", "amount": 450.0, "description": "lunch"})

    def test_read_round_trips_multiple_expenses(self):
        add_expense(self.path, "2026-11-12", "food", 450, "lunch")
        add_expense(self.path, "2026-11-13", "transport", 120, "bus")
        expenses = read_expenses(self.path)
        self.assertEqual(len(expenses), 2)
        self.assertEqual(expenses[1]["category"], "transport")
        self.assertEqual(expenses[1]["amount"], 120.0)

    def test_read_missing_file_is_empty(self):
        self.assertEqual(read_expenses(self.path), [])

    def test_amount_stored_with_two_decimals(self):
        add_expense(self.path, "2026-11-12", "food", 100, "")
        with open(self.path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]["amount"], "100.00")

    def test_add_invalid_date_does_not_create_file(self):
        with self.assertRaises(ValueError):
            add_expense(self.path, "2026-02-30", "food", 100)
        self.assertFalse(os.path.exists(self.path))

    def test_add_invalid_amount_does_not_create_file(self):
        with self.assertRaises(ValueError):
            add_expense(self.path, "2026-11-12", "food", -50)
        self.assertFalse(os.path.exists(self.path))

    def test_description_with_comma_survives_csv(self):
        add_expense(self.path, "2026-11-12", "food", 300, "rice, daal and roti")
        self.assertEqual(read_expenses(self.path)[0]["description"], "rice, daal and roti")


class TestTotalsAndSummaries(unittest.TestCase):
    def setUp(self):
        self.expenses = [
            {"date": "2026-11-10", "category": "food", "amount": 450.0, "description": "lunch"},
            {"date": "2026-11-11", "category": "food", "amount": 200.0, "description": "snacks"},
            {"date": "2026-11-11", "category": "transport", "amount": 120.0, "description": "bus"},
            {"date": "2026-10-05", "category": "books", "amount": 1500.0, "description": "python book"},
        ]

    def test_total_spent(self):
        self.assertEqual(total_spent(self.expenses), 2270.0)

    def test_total_of_empty_list_is_zero(self):
        self.assertEqual(total_spent([]), 0)

    def test_summary_by_category(self):
        self.assertEqual(
            summary_by_category(self.expenses),
            {"books": 1500.0, "food": 650.0, "transport": 120.0},
        )

    def test_summary_by_category_empty(self):
        self.assertEqual(summary_by_category([]), {})

    def test_summary_by_month(self):
        self.assertEqual(
            summary_by_month(self.expenses),
            {"2026-10": 1500.0, "2026-11": 770.0},
        )

    def test_summary_by_month_empty(self):
        self.assertEqual(summary_by_month([]), {})


class TestDelete(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "expenses.csv")
        add_expense(self.path, "2026-11-10", "food", 450, "lunch")
        add_expense(self.path, "2026-11-11", "transport", 120, "bus")
        add_expense(self.path, "2026-11-12", "books", 800, "notes")

    def tearDown(self):
        self.tmp.cleanup()

    def test_delete_middle_row(self):
        removed = delete_expense(self.path, 2)
        self.assertEqual(removed["category"], "transport")
        remaining = read_expenses(self.path)
        self.assertEqual(len(remaining), 2)
        self.assertEqual([e["category"] for e in remaining], ["food", "books"])

    def test_delete_out_of_range_raises(self):
        for bad in [0, 4, 99, -1]:
            with self.subTest(bad=bad):
                with self.assertRaises(IndexError):
                    delete_expense(self.path, bad)

    def test_delete_last_row_leaves_header_only(self):
        delete_expense(self.path, 1)
        delete_expense(self.path, 1)
        delete_expense(self.path, 1)
        self.assertEqual(read_expenses(self.path), [])


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "expenses.csv")
        self.script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expense_tracker.py")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, self.script, *args, "--file", self.path],
            capture_output=True, text=True, timeout=30,
        )

    def test_cli_add_list_total(self):
        added = self.run_cli("add", "--date", "2026-11-12", "--category", "food",
                             "--amount", "450", "--description", "lunch")
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertIn("Added:", added.stdout)

        listed = self.run_cli("list")
        self.assertEqual(listed.returncode, 0)
        self.assertIn("food", listed.stdout)
        self.assertIn("450.00", listed.stdout)

        total = self.run_cli("total")
        self.assertEqual(total.returncode, 0)
        self.assertIn("450.00", total.stdout)

    def test_cli_summary_by_category(self):
        self.run_cli("add", "--date", "2026-11-12", "--category", "food", "--amount", "450")
        self.run_cli("add", "--date", "2026-11-12", "--category", "transport", "--amount", "120")
        out = self.run_cli("summary", "--by", "category")
        self.assertEqual(out.returncode, 0)
        self.assertIn("food: 450.00", out.stdout)
        self.assertIn("transport: 120.00", out.stdout)

    def test_cli_bad_date_exits_nonzero(self):
        out = self.run_cli("add", "--date", "2026-02-30", "--category", "food", "--amount", "100")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("Error:", out.stderr)

    def test_cli_delete(self):
        self.run_cli("add", "--date", "2026-11-12", "--category", "food", "--amount", "450")
        out = self.run_cli("delete", "1")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("Deleted:", out.stdout)
        self.assertEqual(read_expenses(self.path), [])


if __name__ == "__main__":
    unittest.main()
