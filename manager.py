"""Everything the app can do with clients, hours and invoices.

FreelanceRepository is the only class that talks to the database, and the
screens only talk to it (Orthogonality). The date is always passed in as
`today`, so the tests can choose the date instead of using the clock.
"""

from dataclasses import dataclass
from datetime import date

from invoices import (DEFAULT_RATE, PAYMENT_DAYS, check_name, check_payment,
                      days_late,
                      hours_in_month, invoice_number, invoice_status,
                      invoice_text, invoice_total, paid_in_month, parse_date,
                      parse_hours, parse_rate, payment_due_date, sum_overdue,
                      sum_unpaid)


@dataclass
class Client:
    """A business you do work for."""

    id: int
    name: str
    contact: str
    email: str


@dataclass
class TimeEntry:
    """One piece of work: when, what, for whom and how long."""

    id: int
    client_id: int
    client_name: str
    work_date: date
    description: str
    hours: float
    invoice_id: int | None

    @property
    def billed(self):
        """True once the hours have been put on an invoice."""
        return self.invoice_id is not None


@dataclass
class Invoice:
    """A bill sent to a client for their unbilled hours."""

    id: int
    number: str
    client_id: int
    client_name: str
    issue_date: date
    due_date: date
    hours: float
    rate: float
    total: float
    paid: bool
    paid_date: date | None
    payment_method: str | None = None
    payment_reference: str | None = None

    @property
    def proof(self):
        """How the client paid, for example "Bank transfer · Ref 123"."""
        if not self.paid or not self.payment_method:
            return ""
        return f"{self.payment_method} · {self.payment_reference}"

    def status(self, today):
        """"Overdue", "Paid" or "Due" on the given day."""
        return invoice_status(self.paid, self.due_date, today)

    def days_late(self, today):
        """How many days late the payment is (0 if it is not late)."""
        return days_late(self.paid, self.due_date, today)


@dataclass
class Summary:
    """The numbers on the dashboard."""

    owed: float
    overdue: float
    overdue_count: int
    hours_this_month: float
    paid_this_month: float
    client_count: int


def _to_date(text):
    """Dates are stored as "YYYY-MM-DD" text in the database."""
    return date.fromisoformat(text) if text else None


class FreelanceRepository:
    """Saves and loads clients, hours and invoices."""

    def __init__(self, db):
        self.db = db
        for key, value in (("hourly_rate", DEFAULT_RATE),
                           ("payment_days", PAYMENT_DAYS)):
            self.db.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, str(value)))

    # ------------------------------------------------------------ settings

    def get_rate(self):
        """Your current hourly rate in pounds."""
        row = self.db.fetch_one(
            "SELECT value FROM settings WHERE key = 'hourly_rate'")
        return float(row["value"])

    def set_rate(self, text):
        """Change the hourly rate used for new invoices."""
        rate = parse_rate(text)
        self.db.execute(
            "UPDATE settings SET value = ? WHERE key = 'hourly_rate'",
            (str(rate),))
        return rate

    def get_payment_days(self):
        """How many days clients have to pay."""
        row = self.db.fetch_one(
            "SELECT value FROM settings WHERE key = 'payment_days'")
        return int(row["value"])

    # ------------------------------------------------------------- clients

    def add_client(self, name, contact="", email=""):
        """Add a client and return their id."""
        name = check_name(name)
        self._check_unique_name(name)
        return self.db.execute(
            "INSERT INTO clients (name, contact, email) VALUES (?, ?, ?)",
            (name, contact.strip(), email.strip()))

    def update_client(self, client_id, name, contact="", email=""):
        """Change a client's details."""
        name = check_name(name)
        self._check_unique_name(name, ignore_id=client_id)
        self.db.execute(
            "UPDATE clients SET name = ?, contact = ?, email = ? "
            "WHERE id = ?",
            (name, contact.strip(), email.strip(), client_id))
        return client_id

    def delete_client(self, client_id):
        """Delete a client and their unbilled hours.

        A client with invoices is kept, so your records stay complete.
        """
        has_invoices = self.db.fetch_one(
            "SELECT 1 FROM invoices WHERE client_id = ?", (client_id,))
        if has_invoices:
            raise ValueError("You can't delete a client who has invoices.")
        self.db.execute("DELETE FROM clients WHERE id = ?", (client_id,))

    def list_clients(self):
        """Every client, A to Z."""
        rows = self.db.fetch_all("SELECT * FROM clients ORDER BY name")
        return [Client(**dict(row)) for row in rows]

    def get_client(self, client_id):
        """One client, or ValueError if there is no such client."""
        row = self.db.fetch_one(
            "SELECT * FROM clients WHERE id = ?", (client_id,))
        if row is None:
            raise ValueError("That client doesn't exist.")
        return Client(**dict(row))

    def _check_unique_name(self, name, ignore_id=None):
        row = self.db.fetch_one(
            "SELECT id FROM clients WHERE name = ? COLLATE NOCASE", (name,))
        if row is not None and row["id"] != ignore_id:
            raise ValueError(f"You already have a client called {name}.")

    # --------------------------------------------------------------- hours

    def log_hours(self, client_id, work_date_text, description, hours_text):
        """Record a piece of work and return its id."""
        self.get_client(client_id)
        work_date = parse_date(work_date_text)
        description = " ".join(description.split())
        if not description:
            raise ValueError("Describe the work, like 'Instagram posts'.")
        hours = parse_hours(hours_text)
        return self.db.execute(
            "INSERT INTO time_entries "
            "(client_id, work_date, description, hours) VALUES (?, ?, ?, ?)",
            (client_id, work_date.isoformat(), description, hours))

    def delete_entry(self, entry_id):
        """Delete logged hours that have not been invoiced yet."""
        row = self.db.fetch_one(
            "SELECT invoice_id FROM time_entries WHERE id = ?", (entry_id,))
        if row is None:
            raise ValueError("Those hours don't exist.")
        if row["invoice_id"] is not None:
            raise ValueError("Those hours are already on an invoice.")
        self.db.execute("DELETE FROM time_entries WHERE id = ?", (entry_id,))

    def list_entries(self, client_id=None, unbilled_only=False,
                     invoice_id=None):
        """Logged hours, newest first, optionally filtered."""
        sql = ("SELECT t.*, c.name AS client_name FROM time_entries t "
               "JOIN clients c ON c.id = t.client_id WHERE 1 = 1")
        params = []
        if client_id is not None:
            sql += " AND t.client_id = ?"
            params.append(client_id)
        if unbilled_only:
            sql += " AND t.invoice_id IS NULL"
        if invoice_id is not None:
            sql += " AND t.invoice_id = ?"
            params.append(invoice_id)
        sql += " ORDER BY t.work_date DESC, t.id DESC"
        return [self._entry(row) for row in self.db.fetch_all(sql, params)]

    @staticmethod
    def _entry(row):
        data = dict(row)
        data["work_date"] = _to_date(data["work_date"])
        return TimeEntry(**data)

    # ------------------------------------------------------------ invoices

    def create_invoice(self, client_id, today):
        """Put all of a client's unbilled hours on a new invoice."""
        entries = self.list_entries(client_id, unbilled_only=True)
        if not entries:
            raise ValueError("There are no unbilled hours for this client.")
        hours = round(sum(entry.hours for entry in entries), 2)
        rate = self.get_rate()
        count = self.db.fetch_one("SELECT COUNT(*) AS n FROM invoices")["n"]
        due = payment_due_date(today, self.get_payment_days())
        invoice_id = self.db.execute(
            "INSERT INTO invoices (number, client_id, issue_date, due_date, "
            "hours, rate, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (invoice_number(count), client_id, today.isoformat(),
             due.isoformat(), hours, rate, invoice_total(hours, rate)))
        self.db.execute(
            "UPDATE time_entries SET invoice_id = ? "
            "WHERE client_id = ? AND invoice_id IS NULL",
            (invoice_id, client_id))
        return self.get_invoice(invoice_id)

    def mark_paid(self, invoice_id, today, method, reference):
        """Record that the client has paid, with proof of how they paid."""
        self.get_invoice(invoice_id)
        method, reference = check_payment(method, reference)
        self.db.execute(
            "UPDATE invoices SET paid = 1, paid_date = ?, payment_method = ?, "
            "payment_reference = ? WHERE id = ?",
            (today.isoformat(), method, reference, invoice_id))
        return self.get_invoice(invoice_id)

    def mark_unpaid(self, invoice_id):
        """Undo a payment that was marked by mistake."""
        self.get_invoice(invoice_id)
        self.db.execute(
            "UPDATE invoices SET paid = 0, paid_date = NULL, "
            "payment_method = NULL, payment_reference = NULL WHERE id = ?",
            (invoice_id,))
        return self.get_invoice(invoice_id)

    def list_invoices(self):
        """Every invoice, newest first."""
        rows = self.db.fetch_all(
            "SELECT i.*, c.name AS client_name FROM invoices i "
            "JOIN clients c ON c.id = i.client_id ORDER BY i.id DESC")
        return [self._invoice(row) for row in rows]

    def get_invoice(self, invoice_id):
        """One invoice, or ValueError if there is no such invoice."""
        row = self.db.fetch_one(
            "SELECT i.*, c.name AS client_name FROM invoices i "
            "JOIN clients c ON c.id = i.client_id WHERE i.id = ?",
            (invoice_id,))
        if row is None:
            raise ValueError("That invoice doesn't exist.")
        return self._invoice(row)

    @staticmethod
    def _invoice(row):
        data = dict(row)
        data["paid"] = bool(data["paid"])
        for key in ("issue_date", "due_date", "paid_date"):
            data[key] = _to_date(data[key])
        return Invoice(**data)

    def export_invoice(self, invoice_id):
        """The invoice as plain text, ready to save or send."""
        invoice = self.get_invoice(invoice_id)
        entries = [(e.work_date, e.description, e.hours)
                   for e in reversed(self.list_entries(invoice_id=invoice_id))]
        payment = None
        if invoice.paid and invoice.payment_method:
            payment = (invoice.paid_date, invoice.payment_method,
                       invoice.payment_reference)
        return invoice_text(invoice.number, invoice.client_name,
                            invoice.issue_date, invoice.due_date, entries,
                            invoice.rate, payment)

    # ----------------------------------------------------------- dashboard

    def summary(self, today):
        """The dashboard numbers for the given day."""
        invoices = self.list_invoices()
        return Summary(
            owed=sum_unpaid(invoices),
            overdue=sum_overdue(invoices, today),
            overdue_count=sum(1 for inv in invoices
                              if inv.status(today) == "Overdue"),
            hours_this_month=hours_in_month(self.list_entries(), today),
            paid_this_month=paid_in_month(invoices, today),
            client_count=len(self.list_clients()))
