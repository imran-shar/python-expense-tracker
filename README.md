# Expense Tracker CLI (CSV) — Day 9

Track everyday spending in a plain CSV file. No database, no paid API,
stdlib only — runs with plain `python3`.

## How to run

```bash
# Add an expense
python expense_tracker.py add --date 2026-11-12 --category food --amount 450 --description "lunch"

# List all expenses (numbered, for delete)
python expense_tracker.py list

# Total spent so far
python expense_tracker.py total

# Spending by category, or by month
python expense_tracker.py summary --by category
python expense_tracker.py summary --by month

# Delete the 2nd expense in the list
python expense_tracker.py delete 2
```

Use `--file my-expenses.csv` with any command to use a different CSV file.
Default file: `expenses.csv` in the current directory.

## CSV format

```
date,category,amount,description
2026-11-12,food,450.00,lunch
2026-11-12,transport,120.00,bus
```

Dates must be real `YYYY-MM-DD` dates, amounts must be greater than 0,
and categories must not be empty. Bad input is rejected with a clear
error and nothing is written to the file.

## Run the tests

```bash
python -m unittest test_expense_tracker
# 27 tests, stdlib only, no network
```

## What you learn

- CSV files with Python's `csv` module (reading, writing, headers, commas in text)
- Validating dates and amounts before saving data
- Summaries and grouping with dictionaries (by category, by month)
- Building a small CLI with `argparse` subcommands (`add`, `list`, `total`, `summary`, `delete`)
