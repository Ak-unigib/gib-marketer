# Gib Marketer

Gib Marketer is a desktop app for a freelance digital marketer to keep track of clients,
hours worked and invoices, and to see who has and hasn't paid.

Built with Python, CustomTkinter (GUI), SQLite (database) and PyTest (tests).

## Run it

```
pip install -r requirements.txt
python main.py
```

On the empty dashboard, click **Load sample data** to see the app with four
example clients.

## Run the tests

From inside the `Software Engineering Project` folder:

```
python -m pytest -q
```

## What it does

| Page      | What you can do                                                  |
|-----------|------------------------------------------------------------------|
| Dashboard | Money owed, overdue invoices, hours this month, paid this month  |
| Clients   | Add, edit and delete the businesses you work for                 |
| Log hours | Record the work you did, for which client and how long           |
| Invoices  | Paid / Due / Overdue boxes, filters, create, mark paid, export   |
| Settings  | Change your hourly rate (old invoices keep their old rate)       |

## Invoice statuses

| Status  | Colour | Meaning                          |
|---------|--------|----------------------------------|
| Paid    | Green  | The client has paid              |
| Due     | Yellow | Not paid yet, but not late       |
| Overdue | Red    | Not paid, and past the due date  |

Click a coloured box (or a filter button) on the Invoices page to see only
those invoices.

## Files

| File             | Job                                                         |
|------------------|-------------------------------------------------------------|
| `main.py`        | Starts the app                                              |
| `gui.py`         | All the screens (no maths, no SQL)                          |
| `manager.py`     | Saves and loads clients, hours and invoices                 |
| `invoices.py`    | Every money and date rule (totals, due dates, overdue)      |
| `database.py`    | The SQLite tables and the only place SQL runs               |
| `sample_data.py` | Example data for a demo                                     |
| `tests/`         | PyTest tests                                                |

## Database tables

- `clients` – name, contact person, email
- `time_entries` – date, work done, hours, and which invoice (if any)
- `invoices` – number, client, issue date, due date, hours, rate, total, paid
- `settings` – hourly rate and payment days

## Design choices

- **DRY** – every calculation is written once, in `invoices.py`.
- **Orthogonality** – the screens never do maths or SQL; they only call
  `FreelanceRepository` in `manager.py`.
- **Reversibility** – all SQL is in `database.py`; a payment marked by
  mistake can be undone with *Mark as unpaid*.
- **Keep it simple** – SQLite (no server), plain functions, plain text
  invoices.
- **Recursion** – `next_working_day` in `invoices.py` calls itself to move
  a due date that lands on a Saturday or Sunday to the next Monday.
- **Testable dates** – the date is passed in as `today`, so tests can pick
  any date instead of using the clock.
