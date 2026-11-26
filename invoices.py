"""Money and date rules for clients, hours and invoices.

Every calculation in the app lives in this file (DRY). The functions are
small and have no database or screen code in them, so each one can be
tested on its own.
"""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

DEFAULT_RATE = 25.0    # £ per hour for a new install
PAYMENT_DAYS = 14      # days a client has to pay an invoice
MAX_HOURS = 24.0       # the most hours one piece of work can be
MAX_RATE = 1000.0      # the highest hourly rate the app accepts
MAX_NAME = 60          # longest client name
MAX_REFERENCE = 80     # longest payment reference
PAYMENT_METHODS = ("Bank transfer", "Cash", "Card", "PayPal")


# ---------------------------------------------------------------- money

def to_pennies(amount):
    """Round money to 2 decimal places, with half a penny rounding up.

    Python's round() works on binary floats, so round(33.325, 2) gives
    33.32. Decimal rounds the way an invoice should: 33.33.
    """
    return float(Decimal(str(amount)).quantize(Decimal("0.01"),
                                               rounding=ROUND_HALF_UP))


def invoice_total(hours, rate):
    """Hours worked times the hourly rate, rounded to pennies."""
    return to_pennies(Decimal(str(hours)) * Decimal(str(rate)))


def money(amount):
    """Format an amount as pounds, for example £1,250.00."""
    return f"£{amount:,.2f}"


def sum_unpaid(invoices):
    """Total of every invoice that has not been paid yet."""
    return to_pennies(sum(inv.total for inv in invoices
                          if not inv.paid))


def sum_overdue(invoices, today):
    """Total of every invoice that is overdue today."""
    return to_pennies(sum(inv.total for inv in invoices
                          if is_overdue(inv.paid, inv.due_date, today)))


def owed_by_client(invoices):
    """Unpaid money per client, biggest first: [(name, amount), ...]."""
    owed = {}
    for inv in invoices:
        if not inv.paid:
            owed[inv.client_name] = owed.get(inv.client_name, 0) + inv.total
    return sorted(((name, to_pennies(amount)) for name, amount in
                   owed.items()), key=lambda pair: (-pair[1], pair[0]))


def paid_in_month(invoices, today):
    """Money received in the same month as today."""
    return to_pennies(sum(inv.total for inv in invoices
                          if inv.paid and inv.paid_date is not None
                          and same_month(inv.paid_date, today)))


def hours_in_month(entries, today):
    """Hours logged in the same month as today."""
    return round(sum(entry.hours for entry in entries
                     if same_month(entry.work_date, today)), 2)


# ---------------------------------------------------------------- dates

def same_month(day, today):
    """True when day is in the same month and year as today."""
    return (day.year, day.month) == (today.year, today.month)


def next_working_day(day):
    """Move a date forward until it is a weekday (a recursive function).

    Base case: Monday to Friday (weekday 0 to 4) is returned as it is.
    Recursive case: a Saturday or Sunday calls this function again with
    the next day, so Saturday -> Sunday -> Monday.
    """
    if day.weekday() < 5:
        return day
    return next_working_day(day + timedelta(days=1))


def payment_due_date(issue_date, payment_days=PAYMENT_DAYS):
    """The date the client must pay by, never a Saturday or Sunday."""
    return next_working_day(issue_date + timedelta(days=payment_days))


def is_overdue(paid, due_date, today):
    """An unpaid invoice is overdue after its due date."""
    return not paid and today > due_date


def days_late(paid, due_date, today):
    """How many days late an overdue invoice is (0 if it is not late)."""
    if not is_overdue(paid, due_date, today):
        return 0
    return (today - due_date).days


def invoice_status(paid, due_date, today):
    """Return "Overdue", "Paid" or "Due" for one invoice."""
    if is_overdue(paid, due_date, today):
        return "Overdue"
    if paid:
        return "Paid"
    return "Due"


# ---------------------------------------------------------------- invoices

def invoice_number(existing_count):
    """The next invoice number: INV-001, INV-002 and so on."""
    return f"INV-{existing_count + 1:03d}"


def invoice_text(number, client_name, issue_date, due_date, entries, rate,
                 payment=None):
    """Plain-text invoice that can be saved and sent to a client.

    Args:
        entries: a list of (work_date, description, hours) tuples.
        payment: (paid_date, method, reference) once the client has paid.
    """
    hours = round(sum(entry[2] for entry in entries), 2)
    lines = [
        f"INVOICE {number}",
        "",
        f"To:       {client_name}",
        f"Issued:   {issue_date.isoformat()}",
        f"Pay by:   {due_date.isoformat()}",
        "",
        f"{'Date':<12}{'Work':<34}{'Hours':>7}",
        "-" * 53,
    ]
    for work_date, description, entry_hours in entries:
        lines.append(f"{work_date.isoformat():<12}{description[:33]:<34}"
                     f"{entry_hours:>7g}")
    lines += [
        "-" * 53,
        f"{'Total hours':<46}{hours:>7g}",
        f"{'Rate per hour':<46}{money(rate):>7}",
        f"{'AMOUNT DUE':<41}{money(invoice_total(hours, rate)):>12}",
    ]
    if payment is not None:
        paid_date, method, reference = payment
        lines += ["", f"PAID on {paid_date.isoformat()} by {method}",
                  f"Reference: {reference}"]
    return "\n".join(lines)


# ---------------------------------------------------------------- input

def parse_hours(text):
    """Turn typed hours such as "2.5" into a number, or raise ValueError."""
    try:
        hours = float(text.strip())
    except ValueError:
        raise ValueError("Hours must be a number, like 2.5.") from None
    if hours <= 0 or hours > MAX_HOURS:
        raise ValueError(
            f"Hours must be more than 0 and no more than {MAX_HOURS:g}.")
    return round(hours, 2)


def parse_rate(text):
    """Turn a typed hourly rate into a number, or raise ValueError."""
    try:
        rate = float(text.strip().lstrip("£"))
    except ValueError:
        raise ValueError("The rate must be a number, like 25.") from None
    if rate <= 0 or rate > MAX_RATE:
        raise ValueError(
            f"The rate must be more than 0 and no more than £{MAX_RATE:g}.")
    return round(rate, 2)


def parse_date(text):
    """Turn a typed date such as "2026-11-26" into a date."""
    try:
        return date.fromisoformat(text.strip())
    except ValueError:
        raise ValueError(
            "Use the date format YYYY-MM-DD, like 2026-11-26.") from None


def check_payment(method, reference):
    """Return a tidy (method, reference) pair, or raise ValueError.

    The reference is the proof of payment, for example the bank reference
    or "Client emailed 27 Nov", so it can't be left empty.
    """
    if method not in PAYMENT_METHODS:
        raise ValueError("Choose how the client paid.")
    reference = " ".join(reference.split())
    if not reference:
        raise ValueError("Add a reference as proof, like the bank reference "
                         "or 'Client emailed 27 Nov'.")
    if len(reference) > MAX_REFERENCE:
        raise ValueError(
            f"Keep the reference under {MAX_REFERENCE} characters.")
    return method, reference


def check_name(text):
    """Return a tidy client name, or raise ValueError if it is not valid."""
    name = " ".join(text.split())
    if not name:
        raise ValueError("Enter the client's name.")
    if len(name) > MAX_NAME:
        raise ValueError(f"Keep the name under {MAX_NAME} characters.")
    return name
