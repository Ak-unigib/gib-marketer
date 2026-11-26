"""Example clients, hours and invoices for a demo.

The dates are worked out from `today`, so the demo always shows one paid,
one overdue and two waiting invoices, whatever day it is run.
"""

from datetime import timedelta

SAMPLE_CLIENTS = [
    ("Harbour Gym", "Sam Ellul", "sam@harbourgym.example"),
    ("Bayside Bakery", "Maria Lopez", "orders@baysidebakery.example"),
    ("Rock Café", "Daniel Ward", "hello@rockcafe.example"),
    ("Main Street Barber", "Kevin Ross", "kevin@mainstbarber.example"),
]

# (client, days ago, work, hours, invoice days ago or None, paid days ago)
SAMPLE_WORK = [
    ("Harbour Gym", 32, "Meta Ads campaign setup", 8, 30, 20),
    ("Bayside Bakery", 28, "Google Ads search campaign", 10, 26, None),
    ("Rock Café", 12, "Instagram posts for November", 6, 10, None),
    ("Main Street Barber", 3, "WordPress website", 12, 0, None),
    ("Rock Café", 2, "Instagram story designs", 3, None, None),
]


def load_sample_data(repo, today):
    """Fill an empty app with example data. Returns the number of clients."""
    if repo.list_clients():
        raise ValueError("Sample data can only be loaded into an empty app.")
    ids = {name: repo.add_client(name, contact, email)
           for name, contact, email in SAMPLE_CLIENTS}
    for name, worked, work, hours, invoiced, paid in SAMPLE_WORK:
        work_date = today - timedelta(days=worked)
        repo.log_hours(ids[name], work_date.isoformat(), work, str(hours))
        if invoiced is not None:
            invoice = repo.create_invoice(
                ids[name], today - timedelta(days=invoiced))
            if paid is not None:
                repo.mark_paid(invoice.id, today - timedelta(days=paid),
                               "Bank transfer", "Ref HG-001")
    return len(ids)
