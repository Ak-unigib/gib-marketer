# Live fix guide - Gib Marketer

**Rule:** a paid invoice can never be overdue.

The function is in `invoices.py`, `is_overdue`.

## Before the presentation: plant the bug

Change the three lines of `is_overdue` to:

```python
def is_overdue(paid, due, now):
    """An invoice is overdue after its due date."""
    return now > due
```

Save, then run `python -m pytest -q`: **7 failed, 74 passed**.

In the app (with sample data loaded), open **Invoices**: the paid Harbour Gym
invoice turns red and says it is late. The coloured boxes at the top show it
best: **Paid: 0 invoices** and **Overdue: 2 invoices · £450.00**, when it
should be Paid 1 and Overdue 1 · £250.00.

## Live: the 5 steps

1. **Restate** – "A paid invoice should never be overdue, but the app says
   Harbour Gym is late even though they paid."
2. **Locate** – run the tests; `test_paid_invoice_is_never_overdue` fails,
   which points to `is_overdue` in `invoices.py`.
3. **Change** – fix all three lines:

   ```python
   def is_overdue(paid, due_date, today):
       """An unpaid invoice is overdue after its due date."""
       return not paid and today > due_date
   ```

4. **Run** – `python -m pytest -q`: **81 passed**. Open the app again:
   Harbour Gym is green and Paid, and the boxes show Paid 1 · £200.00 and
   Overdue 1 · £250.00.
5. **Explain** – "`not paid and` means the date only matters if the invoice
   hasn't been paid. The dashboard, the status column and the totals all use
   this one function, so fixing it once fixes everything (DRY)."
