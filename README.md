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
| Invoices  | Turn hours into an invoice, mark it paid with proof, export it   |
| Settings  | Change your hourly rate (old invoices keep their old rate)       |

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
- `invoices` – number, client, issue date, due date, hours, rate, total,
  paid, and the proof of payment (method and reference)
- `settings` – hourly rate and payment days

## Design choices

- **DRY** – every calculation is written once, in `invoices.py`.
- **Orthogonality** – the screens never do maths or SQL; they only call
  `FreelanceRepository` in `manager.py`.
- **Reversibility** – all SQL is in `database.py`; a payment marked by
  mistake can be undone with *Mark as unpaid*.
- **Keep it simple** – SQLite (no server), plain functions, plain text
  invoices.
- **Proof of payment** – *Mark as paid* asks how the client paid (bank
  transfer, cash, card or PayPal) and for a reference, which is saved with
  the invoice and printed on the exported invoice.
- **Safe upgrades** – a database made by an older version gets the new
  payment columns added automatically, so no saved data is lost.
- **Recursion** – `next_working_day` in `invoices.py` calls itself to move
  a due date that lands on a Saturday or Sunday to the next Monday.
- **Testable dates** – the date is passed in as `today`, so tests can pick
  any date instead of using the clock.
