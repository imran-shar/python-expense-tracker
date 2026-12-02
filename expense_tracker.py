"""Expense Tracker CLI — Day 9 of the Daily AI & CS Mini Projects.

Track everyday spending in a plain CSV file (no database, no paid API,
stdlib only). Add an expense, list them, see the total, and summarise
spending by category or by month.

Usage:
    python expense_tracker.py add --date 2026-11-12 --category food --amount 450 --description "lunch"
    python expense_tracker.py list
    python expense_tracker.py total
    python expense_tracker.py summary --by category
    python expense_tracker.py summary --by month
    python expense_tracker.py delete 2

    python expense_tracker.py add ... --file my-expenses.csv   # custom file

CSV format: date,category,amount,description  (date is YYYY-MM-DD)
Default file: expenses.csv in the current directory.
"""

import argparse
import csv
import os
import sys
from datetime import datetime

FIELDNAMES = ["date", "category", "amount", "description"]
DEFAULT_FILE = "expenses.csv"


def validate_date(date_str):
    """Return the date string if it is a real YYYY-MM-DD date, else raise ValueError."""
    if not isinstance(date_str, str):
        raise ValueError("date must be a YYYY-MM-DD string")
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"invalid date '{date_str}' — use YYYY-MM-DD")
    return date_str


def validate_amount(amount):
    """Return amount as a float > 0, else raise ValueError."""
    try:
        value = float(amount)
    except (TypeError, ValueError):
        raise ValueError(f"invalid amount '{amount}' — must be a number")
    if value <= 0:
        raise ValueError("amount must be greater than 0")
    return value


def validate_category(category):
    """Return a stripped, non-empty category, else raise ValueError."""
    if not isinstance(category, str) or not category.strip():
        raise ValueError("category must not be empty")
    return category.strip()


def add_expense(path, date_str, category, amount, description=""):
    """Append one expense row to the CSV file and return it as a dict."""
    date_str = validate_date(date_str)
    category = validate_category(category)
    amount = validate_amount(amount)
    description = (description or "").strip()
    row = {
        "date": date_str,
        "category": category,
        "amount": f"{amount:.2f}",
        "description": description,
    }
    file_exists = os.path.exists(path) and os.path.getsize(path) > 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
    return {"date": date_str, "category": category, "amount": amount, "description": description}


def read_expenses(path):
    """Return all expenses as a list of dicts (amount as float). Missing file -> []."""
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        expenses = []
        for row in reader:
            if not row or not row.get("date"):
                continue
            expenses.append({
                "date": row["date"],
                "category": row["category"],
                "amount": float(row["amount"]),
                "description": row.get("description") or "",
            })
        return expenses


def total_spent(expenses):
    """Total of all expenses, rounded to 2 decimals."""
    return round(sum(e["amount"] for e in expenses), 2)


def summary_by_category(expenses):
    """Dict of category -> total spent, sorted highest first."""
    totals = {}
    for e in expenses:
        totals[e["category"]] = round(totals.get(e["category"], 0) + e["amount"], 2)
    return dict(sorted(totals.items(), key=lambda kv: kv[1], reverse=True))


def summary_by_month(expenses):
    """Dict of YYYY-MM -> total spent, sorted by month."""
    totals = {}
    for e in expenses:
        month = e["date"][:7]
        totals[month] = round(totals.get(month, 0) + e["amount"], 2)
    return dict(sorted(totals.items()))


def delete_expense(path, index):
    """Delete the expense at 1-based position `index`; return the deleted row.

    Raises IndexError if the position does not exist.
    """
    expenses = read_expenses(path)
    if index < 1 or index > len(expenses):
        raise IndexError(f"no expense at position {index} (have {len(expenses)})")
    removed = expenses.pop(index - 1)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for e in expenses:
            writer.writerow({
                "date": e["date"],
                "category": e["category"],
                "amount": f"{e['amount']:.2f}",
                "description": e["description"],
            })
    return removed


def build_parser():
    parser = argparse.ArgumentParser(description="Expense Tracker CLI — track spending in a CSV file.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add an expense")
    p_add.add_argument("--date", required=True, help="date, YYYY-MM-DD")
    p_add.add_argument("--category", required=True, help="e.g. food, transport, books")
    p_add.add_argument("--amount", required=True, type=float, help="amount spent, e.g. 450")
    p_add.add_argument("--description", default="", help="optional note")
    p_add.add_argument("--file", default=DEFAULT_FILE, help="CSV file (default: expenses.csv)")

    p_list = sub.add_parser("list", help="list all expenses")
    p_list.add_argument("--file", default=DEFAULT_FILE)

    p_total = sub.add_parser("total", help="show total spent")
    p_total.add_argument("--file", default=DEFAULT_FILE)

    p_sum = sub.add_parser("summary", help="summarise spending")
    p_sum.add_argument("--by", choices=["category", "month"], default="category")
    p_sum.add_argument("--file", default=DEFAULT_FILE)

    p_del = sub.add_parser("delete", help="delete an expense by its list number")
    p_del.add_argument("index", type=int, help="1-based number from `list`")
    p_del.add_argument("--file", default=DEFAULT_FILE)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "add":
            row = add_expense(args.file, args.date, args.category, args.amount, args.description)
            print(f"Added: {row['date']} | {row['category']} | {row['amount']:.2f} | {row['description']}")
        elif args.command == "list":
            expenses = read_expenses(args.file)
            if not expenses:
                print("No expenses yet.")
            for i, e in enumerate(expenses, 1):
                print(f"{i}. {e['date']} | {e['category']} | {e['amount']:.2f} | {e['description']}")
        elif args.command == "total":
            print(f"Total spent: {total_spent(read_expenses(args.file)):.2f}")
        elif args.command == "summary":
            expenses = read_expenses(args.file)
            totals = summary_by_category(expenses) if args.by == "category" else summary_by_month(expenses)
            if not totals:
                print("No expenses yet.")
            for key, value in totals.items():
                print(f"{key}: {value:.2f}")
        elif args.command == "delete":
            removed = delete_expense(args.file, args.index)
            print(f"Deleted: {removed['date']} | {removed['category']} | {removed['amount']:.2f}")
    except (ValueError, IndexError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
