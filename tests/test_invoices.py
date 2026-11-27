"""Unit tests for invoices.py (run with: python -m pytest)."""

from dataclasses import dataclass
from datetime import date

import pytest

from invoices import (check_name, days_late, hours_in_month, invoice_number,
                      invoice_status, invoice_text, invoice_total,
                      is_overdue, money, next_working_day, owed_by_client,
                      paid_in_month,
                      parse_date, parse_hours, parse_rate, payment_due_date,
                      same_month, sum_overdue, sum_unpaid,
                      totals_by_status)

TODAY = date(2026, 11, 26)
LAST_WEEK = date(2026, 11, 19)
NEXT_WEEK = date(2026, 12, 3)


@dataclass
class FakeInvoice:
    total: float
    paid: bool
    due_date: date
    paid_date: date | None = None


@dataclass
class NamedInvoice:
    client_name: str
    total: float
    paid: bool


@dataclass
class FakeEntry:
    work_date: date
    hours: float


# ---------------------------------------------------------------- money

def test_invoice_total_is_hours_times_rate():
    assert invoice_total(8, 25) == 200


def test_invoice_total_rounds_half_a_penny_up():
    assert invoice_total(1.333, 25) == 33.33
    assert invoice_total(1.25, 25.5) == 31.88


def test_money_format():
    assert money(1250) == "£1,250.00"
    assert money(0) == "£0.00"


def test_sum_unpaid_ignores_paid_invoices():
    invoices = [FakeInvoice(200, True, LAST_WEEK),
                FakeInvoice(150, False, NEXT_WEEK),
                FakeInvoice(250, False, LAST_WEEK)]
    assert sum_unpaid(invoices) == 400


def test_sum_overdue_only_counts_late_unpaid_invoices():
    invoices = [FakeInvoice(200, True, LAST_WEEK),
                FakeInvoice(150, False, NEXT_WEEK),
                FakeInvoice(250, False, LAST_WEEK)]
    assert sum_overdue(invoices, TODAY) == 250


def test_owed_by_client_adds_up_unpaid_invoices_biggest_first():
    invoices = [NamedInvoice("Rock Café", 150, False),
                NamedInvoice("Harbour Gym", 200, True),
                NamedInvoice("Bayside Bakery", 250, False),
                NamedInvoice("Rock Café", 120, False)]
    assert owed_by_client(invoices) == [("Rock Café", 270),
                                        ("Bayside Bakery", 250)]


def test_paid_in_month_uses_the_payment_date():
    invoices = [FakeInvoice(200, True, LAST_WEEK, date(2026, 11, 3)),
                FakeInvoice(90, True, LAST_WEEK, date(2026, 10, 30)),
                FakeInvoice(150, False, NEXT_WEEK)]
    assert paid_in_month(invoices, TODAY) == 200


def test_hours_in_month():
    entries = [FakeEntry(date(2026, 11, 2), 3),
               FakeEntry(date(2026, 11, 25), 2.5),
               FakeEntry(date(2026, 10, 31), 8)]
    assert hours_in_month(entries, TODAY) == 5.5


# ---------------------------------------------------------------- dates

def test_same_month_checks_the_year_too():
    assert same_month(date(2026, 11, 1), TODAY)
    assert not same_month(date(2025, 11, 1), TODAY)


def test_payment_due_date_is_14_days_by_default():
    assert payment_due_date(TODAY) == date(2026, 12, 10)


def test_payment_due_date_with_other_terms():
    assert payment_due_date(TODAY, 7) == date(2026, 12, 3)


def test_next_working_day_keeps_a_weekday():
    assert next_working_day(TODAY) == TODAY            # Thursday


def test_next_working_day_moves_saturday_to_monday():
    assert next_working_day(date(2026, 11, 28)) == date(2026, 11, 30)


def test_next_working_day_moves_sunday_to_monday():
    assert next_working_day(date(2026, 11, 29)) == date(2026, 11, 30)


def test_due_date_on_a_weekend_moves_to_monday():
    # 26 Nov + 30 days is Saturday 26 Dec, so pay by Monday 28 Dec
    assert payment_due_date(TODAY, 30) == date(2026, 12, 28)


def test_unpaid_invoice_after_due_date_is_overdue():
    assert is_overdue(False, LAST_WEEK, TODAY)


def test_invoice_is_not_overdue_on_its_due_date():
    assert not is_overdue(False, TODAY, TODAY)


def test_paid_invoice_is_never_overdue():
    assert not is_overdue(True, LAST_WEEK, TODAY)


def test_days_late():
    assert days_late(False, LAST_WEEK, TODAY) == 7
    assert days_late(False, NEXT_WEEK, TODAY) == 0


def test_paid_invoice_is_zero_days_late():
    assert days_late(True, LAST_WEEK, TODAY) == 0


@pytest.mark.parametrize("paid, due, expected", [
    (False, NEXT_WEEK, "Due"),
    (False, LAST_WEEK, "Overdue"),
    (True, NEXT_WEEK, "Paid"),
    (True, LAST_WEEK, "Paid"),
])
def test_invoice_status(paid, due, expected):
    assert invoice_status(paid, due, TODAY) == expected


def test_totals_by_status_counts_each_group():
    invoices = [FakeInvoice(200, True, NEXT_WEEK),
                FakeInvoice(150, False, NEXT_WEEK),
                FakeInvoice(250, False, LAST_WEEK),
                FakeInvoice(100, False, LAST_WEEK)]
    assert totals_by_status(invoices, TODAY) == {
        "Paid": (1, 200), "Due": (1, 150), "Overdue": (2, 350)}


def test_totals_by_status_with_no_invoices():
    assert totals_by_status([], TODAY) == {
        "Paid": (0, 0), "Due": (0, 0), "Overdue": (0, 0)}


# ---------------------------------------------------------------- invoices

def test_invoice_numbers_count_up():
    assert invoice_number(0) == "INV-001"
    assert invoice_number(9) == "INV-010"


def test_invoice_text_shows_the_work_and_total():
    text = invoice_text("INV-004", "Rock Café", TODAY, NEXT_WEEK,
                        [(LAST_WEEK, "Instagram posts", 6),
                         (TODAY, "Story designs", 2)], 25)
    assert "INVOICE INV-004" in text
    assert "Rock Café" in text
    assert "Instagram posts" in text
    assert "£200.00" in text
    assert "2026-12-03" in text


# ---------------------------------------------------------------- input

@pytest.mark.parametrize("text, expected", [
    ("2.5", 2.5), (" 8 ", 8), ("24", 24), ("0.25", 0.25)])
def test_parse_hours_accepts_numbers(text, expected):
    assert parse_hours(text) == expected


@pytest.mark.parametrize("text", ["", "two", "0", "-3", "25"])
def test_parse_hours_rejects_bad_input(text):
    with pytest.raises(ValueError):
        parse_hours(text)


def test_parse_rate_accepts_a_pound_sign():
    assert parse_rate("£30") == 30


@pytest.mark.parametrize("text", ["", "abc", "0", "-10", "5000"])
def test_parse_rate_rejects_bad_input(text):
    with pytest.raises(ValueError):
        parse_rate(text)


def test_parse_date():
    assert parse_date(" 2026-11-26 ") == TODAY


@pytest.mark.parametrize("text", ["", "26/11/2026", "2026-13-01"])
def test_parse_date_rejects_other_formats(text):
    with pytest.raises(ValueError):
        parse_date(text)


def test_check_name_tidies_spaces():
    assert check_name("  Rock   Café ") == "Rock Café"


@pytest.mark.parametrize("text", ["", "   ", "x" * 61])
def test_check_name_rejects_bad_names(text):
    with pytest.raises(ValueError):
        check_name(text)
