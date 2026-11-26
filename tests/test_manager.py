"""Tests for manager.py, sample_data.py and database.py.

Each test gets its own empty database in memory (see conftest.py).
"""

from datetime import date, timedelta

import pytest

from conftest import TODAY
from database import Database
from sample_data import SAMPLE_CLIENTS, load_sample_data


def days_ago(days):
    return (TODAY - timedelta(days=days)).isoformat()


# -------------------------------------------------------------- database

def test_all_tables_are_created():
    database = Database(":memory:")
    names = {row["name"] for row in database.fetch_all(
        "SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"clients", "time_entries", "invoices", "settings"} <= names
    database.close()


def test_old_database_gets_the_new_payment_columns(tmp_path):
    path = tmp_path / "old.db"
    old = Database(str(path))
    old.connection.executescript(
        "DROP TABLE time_entries; DROP TABLE invoices; "
        "CREATE TABLE invoices (id INTEGER PRIMARY KEY, number TEXT, "
        "paid INTEGER, paid_date TEXT);")
    old.close()
    upgraded = Database(str(path))
    columns = {row["name"] for row in
               upgraded.fetch_all("PRAGMA table_info(invoices)")}
    assert {"payment_method", "payment_reference"} <= columns
    upgraded.close()


def test_default_settings(repo):
    assert repo.get_rate() == 25
    assert repo.get_payment_days() == 14


def test_settings_are_only_added_once(repo):
    repo.set_rate("40")
    repo.__init__(repo.db)
    assert repo.get_rate() == 40


# --------------------------------------------------------------- clients

def test_add_and_list_clients(repo):
    repo.add_client("Rock Café")
    repo.add_client("Bayside Bakery", "Maria", "maria@bakery.example")
    assert [c.name for c in repo.list_clients()] == ["Bayside Bakery",
                                                     "Rock Café"]


def test_client_names_must_be_unique(repo, client_id):
    with pytest.raises(ValueError, match="already have"):
        repo.add_client("rock café")


def test_client_needs_a_name(repo):
    with pytest.raises(ValueError):
        repo.add_client("   ")


def test_update_client(repo, client_id):
    repo.update_client(client_id, "Rock Café Ltd", "Dan", "dan@rc.example")
    client = repo.get_client(client_id)
    assert (client.name, client.contact) == ("Rock Café Ltd", "Dan")


def test_update_client_can_keep_its_own_name(repo, client_id):
    repo.update_client(client_id, "Rock Café", "New contact")
    assert repo.get_client(client_id).contact == "New contact"


def test_delete_client_also_deletes_unbilled_hours(repo, client_id):
    repo.log_hours(client_id, days_ago(1), "Posts", "2")
    repo.delete_client(client_id)
    assert repo.list_clients() == []
    assert repo.list_entries() == []


def test_cannot_delete_client_with_invoices(repo, client_id):
    repo.log_hours(client_id, days_ago(1), "Posts", "2")
    repo.create_invoice(client_id, TODAY)
    with pytest.raises(ValueError, match="has invoices"):
        repo.delete_client(client_id)


def test_missing_client_is_an_error(repo):
    with pytest.raises(ValueError):
        repo.get_client(99)


# ----------------------------------------------------------------- hours

def test_log_hours(repo, client_id):
    repo.log_hours(client_id, "2026-11-20", "Instagram posts", "2.5")
    [item] = repo.list_entries()
    assert item.client_name == "Rock Café"
    assert item.work_date == date(2026, 11, 20)
    assert item.hours == 2.5
    assert not item.billed


def test_log_hours_needs_a_description(repo, client_id):
    with pytest.raises(ValueError):
        repo.log_hours(client_id, "2026-11-20", "  ", "2")


def test_log_hours_rejects_bad_hours(repo, client_id):
    with pytest.raises(ValueError):
        repo.log_hours(client_id, "2026-11-20", "Posts", "lots")


def test_delete_unbilled_hours(repo, client_id):
    entry_id = repo.log_hours(client_id, days_ago(1), "Posts", "2")
    repo.delete_entry(entry_id)
    assert repo.list_entries() == []


def test_cannot_delete_billed_hours(repo, client_id):
    entry_id = repo.log_hours(client_id, days_ago(1), "Posts", "2")
    repo.create_invoice(client_id, TODAY)
    with pytest.raises(ValueError, match="already on an invoice"):
        repo.delete_entry(entry_id)


# -------------------------------------------------------------- invoices

def test_create_invoice_bills_all_unbilled_hours(repo, client_id):
    repo.log_hours(client_id, days_ago(3), "Instagram posts", "6")
    repo.log_hours(client_id, days_ago(1), "Story designs", "2")
    invoice = repo.create_invoice(client_id, TODAY)
    assert invoice.number == "INV-001"
    assert invoice.hours == 8
    assert invoice.total == 200
    assert invoice.due_date == date(2026, 12, 10)
    assert invoice.status(TODAY) == "Due"
    assert repo.list_entries(unbilled_only=True) == []


def test_hours_are_only_billed_once(repo, client_id):
    repo.log_hours(client_id, days_ago(1), "Posts", "2")
    repo.create_invoice(client_id, TODAY)
    with pytest.raises(ValueError, match="no unbilled hours"):
        repo.create_invoice(client_id, TODAY)


def test_invoice_numbers_go_up(repo, client_id):
    for _ in range(2):
        repo.log_hours(client_id, days_ago(1), "Posts", "1")
        invoice = repo.create_invoice(client_id, TODAY)
    assert invoice.number == "INV-002"


def test_new_rate_only_changes_new_invoices(repo, client_id):
    repo.log_hours(client_id, days_ago(2), "Posts", "4")
    first = repo.create_invoice(client_id, TODAY)
    repo.set_rate("30")
    repo.log_hours(client_id, days_ago(1), "Posts", "4")
    second = repo.create_invoice(client_id, TODAY)
    assert repo.get_invoice(first.id).total == 100
    assert second.total == 120


def test_mark_paid_saves_proof_of_payment(repo, client_id):
    repo.log_hours(client_id, days_ago(1), "Posts", "2")
    invoice = repo.create_invoice(client_id, TODAY)
    invoice = repo.mark_paid(invoice.id, TODAY, "Bank transfer",
                             "  Ref   RC-001 ")
    assert invoice.paid and invoice.paid_date == TODAY
    assert invoice.payment_method == "Bank transfer"
    assert invoice.payment_reference == "Ref RC-001"
    assert invoice.proof == "Bank transfer · Ref RC-001"


def test_mark_paid_needs_a_reference(repo, client_id):
    repo.log_hours(client_id, days_ago(1), "Posts", "2")
    invoice = repo.create_invoice(client_id, TODAY)
    with pytest.raises(ValueError, match="reference"):
        repo.mark_paid(invoice.id, TODAY, "Cash", "   ")
    assert not repo.get_invoice(invoice.id).paid


def test_mark_paid_needs_a_known_method(repo, client_id):
    repo.log_hours(client_id, days_ago(1), "Posts", "2")
    invoice = repo.create_invoice(client_id, TODAY)
    with pytest.raises(ValueError, match="how the client paid"):
        repo.mark_paid(invoice.id, TODAY, "Cheque", "Ref 1")


def test_mark_unpaid_clears_the_proof(repo, client_id):
    repo.log_hours(client_id, days_ago(1), "Posts", "2")
    invoice = repo.create_invoice(client_id, TODAY)
    repo.mark_paid(invoice.id, TODAY, "Card", "Receipt 55")
    invoice = repo.mark_unpaid(invoice.id)
    assert not invoice.paid and invoice.paid_date is None
    assert invoice.payment_method is None and invoice.proof == ""


def test_unpaid_invoice_becomes_overdue(repo, client_id):
    repo.log_hours(client_id, days_ago(30), "Posts", "2")
    invoice = repo.create_invoice(client_id, TODAY - timedelta(days=20))
    assert invoice.status(TODAY) == "Overdue"
    assert invoice.days_late(TODAY) == 6


def test_paid_invoice_past_its_due_date_shows_paid(repo, client_id):
    repo.log_hours(client_id, days_ago(30), "Posts", "2")
    invoice = repo.create_invoice(client_id, TODAY - timedelta(days=20))
    repo.mark_paid(invoice.id, TODAY - timedelta(days=10), "Cash",
                   "Paid in person")
    invoice = repo.get_invoice(invoice.id)
    assert invoice.status(TODAY) == "Paid"
    assert invoice.days_late(TODAY) == 0


def test_export_invoice(repo, client_id):
    repo.log_hours(client_id, days_ago(2), "Instagram posts", "6")
    invoice = repo.create_invoice(client_id, TODAY)
    text = repo.export_invoice(invoice.id)
    assert "INV-001" in text and "Instagram posts" in text
    assert "£150.00" in text
    assert "PAID" not in text


def test_export_paid_invoice_shows_the_proof(repo, client_id):
    repo.log_hours(client_id, days_ago(2), "Instagram posts", "6")
    invoice = repo.create_invoice(client_id, TODAY)
    repo.mark_paid(invoice.id, TODAY, "PayPal", "PayPal ID 7XK21")
    text = repo.export_invoice(invoice.id)
    assert "PAID on 2026-11-26 by PayPal" in text
    assert "PayPal ID 7XK21" in text


def test_missing_invoice_is_an_error(repo):
    with pytest.raises(ValueError):
        repo.get_invoice(99)


# ------------------------------------------------------------- dashboard

def test_empty_summary(repo):
    summary = repo.summary(TODAY)
    assert (summary.owed, summary.overdue, summary.client_count) == (0, 0, 0)


def test_sample_data_dashboard(repo):
    load_sample_data(repo, TODAY)
    summary = repo.summary(TODAY)
    assert summary.client_count == len(SAMPLE_CLIENTS)
    assert summary.owed == 250 + 150 + 300
    assert summary.overdue == 250
    assert summary.overdue_count == 1


def test_sample_data_statuses(repo):
    load_sample_data(repo, TODAY)
    statuses = {inv.client_name: inv.status(TODAY)
                for inv in repo.list_invoices()}
    assert statuses == {"Harbour Gym": "Paid", "Bayside Bakery": "Overdue",
                        "Rock Café": "Due", "Main Street Barber": "Due"}


def test_sample_data_paid_invoice_has_proof(repo):
    load_sample_data(repo, TODAY)
    [paid] = [inv for inv in repo.list_invoices() if inv.paid]
    assert paid.client_name == "Harbour Gym"
    assert paid.payment_method == "Bank transfer"


def test_sample_data_leaves_some_hours_unbilled(repo):
    load_sample_data(repo, TODAY)
    [item] = repo.list_entries(unbilled_only=True)
    assert item.client_name == "Rock Café"


def test_sample_data_only_loads_into_an_empty_app(repo, client_id):
    with pytest.raises(ValueError):
        load_sample_data(repo, TODAY)
