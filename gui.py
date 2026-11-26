"""The app's window and screens, built with CustomTkinter.

The screens only show data and collect what the user types. All the
rules live in invoices.py and all the saving and loading in manager.py,
so the look can change without touching either (Orthogonality).
"""

from datetime import date
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from invoices import money
from sample_data import load_sample_data

ctk.set_appearance_mode("light")

THEME = {
    "bg": "#F5F6F8",
    "card": "#FFFFFF",
    "sidebar": "#FFFFFF",
    "text": "#1F2933",
    "muted": "#6B7280",
    "line": "#E5E7EB",
    "accent": "#2563EB",
    "accent_hover": "#1D4ED8",
    "selected": "#E8EEFC",
    "paid": "#15803D",
    "due": "#B45309",
    "overdue": "#B91C1C",
}
STATUS_COLOURS = {"Paid": THEME["paid"], "Due": THEME["due"],
                  "Overdue": THEME["overdue"]}


# --------------------------------------------------------------- helpers

def font(size=14, bold=False):
    """The one font used across the app."""
    return ctk.CTkFont(family="Segoe UI", size=size,
                       weight="bold" if bold else "normal")


def card(parent, **kwargs):
    """A white panel with a thin border."""
    return ctk.CTkFrame(parent, fg_color=THEME["card"], corner_radius=10,
                        border_width=1, border_color=THEME["line"], **kwargs)


def button(parent, text, command, primary=False, width=150):
    """A blue (main action) or white (other action) button."""
    if primary:
        return ctk.CTkButton(parent, text=text, command=command, width=width,
                             height=34, font=font(13, True),
                             fg_color=THEME["accent"],
                             hover_color=THEME["accent_hover"])
    return ctk.CTkButton(parent, text=text, command=command, width=width,
                         height=34, font=font(13), fg_color=THEME["card"],
                         hover_color=THEME["selected"],
                         text_color=THEME["text"], border_width=1,
                         border_color=THEME["line"])


def label(parent, text, size=14, bold=False, colour="text"):
    return ctk.CTkLabel(parent, text=text, font=font(size, bold),
                        text_color=THEME[colour])


def entry(parent, placeholder="", width=200):
    return ctk.CTkEntry(parent, placeholder_text=placeholder, width=width,
                        height=34, font=font(13))


def style_tables(root):
    """Make every ttk table match the app's look."""
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Treeview", font=("Segoe UI", 11), rowheight=30,
                    background=THEME["card"], fieldbackground=THEME["card"],
                    foreground=THEME["text"], borderwidth=0)
    style.configure("Treeview.Heading", font=("Segoe UI", 11, "bold"),
                    background=THEME["bg"], foreground=THEME["muted"],
                    relief="flat")
    style.map("Treeview", background=[("selected", THEME["selected"])],
              foreground=[("selected", THEME["text"])])


def make_table(parent, columns, height=10):
    """A table. columns is a list of (heading, width, align)."""
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    names = [name for name, _, _ in columns]
    table = ttk.Treeview(frame, columns=names, show="headings",
                         height=height, selectmode="browse")
    for name, width, align in columns:
        table.heading(name, text=name, anchor=align)
        table.column(name, width=width, minwidth=width, anchor=align,
                     stretch=True)
    for status, colour in STATUS_COLOURS.items():
        table.tag_configure(status, foreground=colour)
    table.tag_configure("muted", foreground=THEME["muted"])
    scroll = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    table.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return frame, table


def fill_table(table, rows):
    """Replace a table's rows. rows is a list of (id, values, tag)."""
    table.delete(*table.get_children())
    for row_id, values, tag in rows:
        table.insert("", "end", iid=str(row_id), values=values,
                     tags=(tag,) if tag else ())


def selected_id(table):
    """The id of the selected row, or None."""
    selection = table.selection()
    return int(selection[0]) if selection else None


def run_safely(action):
    """Run an action and show any ValueError as a friendly message."""
    try:
        return action()
    except ValueError as error:
        messagebox.showerror("Please check", str(error))
        return None


def status_text(invoice, today):
    """What the Status column says, for example "12 days late"."""
    status = invoice.status(today)
    if status == "Overdue":
        late = invoice.days_late(today)
        return f"Overdue - {late} day{'s' if late != 1 else ''} late"
    if status == "Paid":
        return f"Paid {invoice.paid_date:%d %b}"
    return f"Due {invoice.due_date:%d %b}"


INVOICE_COLUMNS = [("No.", 80, "w"), ("Client", 170, "w"),
                   ("Issued", 100, "w"), ("Hours", 70, "e"),
                   ("Total", 100, "e"), ("Status", 190, "w")]


def invoice_rows(invoices, today):
    return [(inv.id, (inv.number, inv.client_name, f"{inv.issue_date:%d %b}",
                      f"{inv.hours:g}", money(inv.total),
                      status_text(inv, today)), inv.status(today))
            for inv in invoices]


# ----------------------------------------------------------------- pages

class Page(ctk.CTkFrame):
    """Base class for the screens on the right of the sidebar."""

    title = ""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=THEME["bg"], corner_radius=0)
        self.app = app
        label(self, self.title, 24, True).pack(anchor="w", padx=28,
                                               pady=(22, 14))

    @property
    def repo(self):
        return self.app.repo

    def refresh(self):
        """Reload the data shown on this page."""


class StatCard(ctk.CTkFrame):
    """One number on the dashboard."""

    def __init__(self, parent, title, colour="text"):
        super().__init__(parent, fg_color=THEME["card"], corner_radius=10,
                         border_width=1, border_color=THEME["line"])
        label(self, title, 12, colour="muted").pack(anchor="w", padx=16,
                                                    pady=(12, 0))
        self.value = label(self, "-", 24, True, colour)
        self.value.pack(anchor="w", padx=16, pady=(0, 12))


class DashboardPage(Page):
    title = "Dashboard"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.pack(fill="x", padx=28)
        self.owed = StatCard(cards, "Owed to you")
        self.overdue = StatCard(cards, "Overdue", "overdue")
        self.hours = StatCard(cards, "Hours this month")
        self.paid = StatCard(cards, "Paid this month", "paid")
        for column, stat in enumerate((self.owed, self.overdue, self.hours,
                                       self.paid)):
            cards.grid_columnconfigure(column, weight=1, uniform="stat")
            stat.grid(row=0, column=column, sticky="ew",
                      padx=(0 if column == 0 else 12, 0))

        panel = card(self)
        panel.pack(fill="both", expand=True, padx=28, pady=20)
        top = ctk.CTkFrame(panel, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(14, 8))
        label(top, "Invoices", 16, True).pack(side="left")
        self.sample_button = button(top, "Load sample data",
                                    self.load_sample)
        frame, self.table = make_table(panel, INVOICE_COLUMNS, height=8)
        frame.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        self.empty = label(panel, "Add a client, log some hours, then "
                           "create your first invoice.", 13, colour="muted")

    def refresh(self):
        today = self.app.today()
        summary = self.repo.summary(today)
        self.owed.value.configure(text=money(summary.owed))
        overdue = money(summary.overdue)
        if summary.overdue_count:
            overdue += f"  ({summary.overdue_count})"
        self.overdue.value.configure(text=overdue)
        self.hours.value.configure(text=f"{summary.hours_this_month:g}")
        self.paid.value.configure(text=money(summary.paid_this_month))
        fill_table(self.table,
                   invoice_rows(self.repo.list_invoices(), today))
        if summary.client_count == 0:
            self.sample_button.pack(side="right")
            self.empty.pack(pady=(0, 14))
        else:
            self.sample_button.pack_forget()
            self.empty.pack_forget()

    def load_sample(self):
        if run_safely(lambda: load_sample_data(self.repo,
                                               self.app.today())):
            self.app.refresh_all()


class ClientsPage(Page):
    title = "Clients"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=28)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=16)
        self.name = entry(row, "Business name", 210)
        self.contact = entry(row, "Contact person", 180)
        self.email = entry(row, "Email", 230)
        for widget in (self.name, self.contact, self.email):
            widget.pack(side="left", padx=(0, 10))
        buttons = ctk.CTkFrame(form, fg_color="transparent")
        buttons.pack(fill="x", padx=18, pady=(0, 16))
        button(buttons, "Add client", self.add, primary=True).pack(
            side="left")
        button(buttons, "Save changes", self.update).pack(side="left",
                                                          padx=10)
        button(buttons, "Delete", self.delete, width=100).pack(side="left")
        button(buttons, "Clear", self.clear, width=100).pack(
            side="left", padx=10)

        frame, self.table = make_table(
            self, [("Business", 220, "w"), ("Contact", 170, "w"),
                   ("Email", 250, "w"), ("Unbilled hours", 120, "e")],
            height=12)
        frame.pack(fill="both", expand=True, padx=28, pady=20)
        self.table.bind("<<TreeviewSelect>>", self.on_select)

    def refresh(self):
        unbilled = {}
        for item in self.repo.list_entries(unbilled_only=True):
            unbilled[item.client_id] = unbilled.get(item.client_id,
                                                    0) + item.hours
        fill_table(self.table, [
            (c.id, (c.name, c.contact, c.email,
                    f"{unbilled.get(c.id, 0):g}"), None)
            for c in self.repo.list_clients()])

    def form_values(self):
        return self.name.get(), self.contact.get(), self.email.get()

    def on_select(self, _event=None):
        client_id = selected_id(self.table)
        if client_id is None:
            return
        client = self.repo.get_client(client_id)
        for widget, value in ((self.name, client.name),
                              (self.contact, client.contact),
                              (self.email, client.email)):
            widget.delete(0, "end")
            widget.insert(0, value)

    def add(self):
        if run_safely(lambda: self.repo.add_client(*self.form_values())):
            self.clear()
            self.app.refresh_all()

    def update(self):
        client_id = selected_id(self.table)
        if client_id is None:
            messagebox.showinfo("Clients", "Choose a client in the list.")
            return
        if run_safely(lambda: self.repo.update_client(
                client_id, *self.form_values())):
            self.app.refresh_all()

    def delete(self):
        client_id = selected_id(self.table)
        if client_id is None:
            messagebox.showinfo("Clients", "Choose a client in the list.")
            return
        name = self.repo.get_client(client_id).name
        if messagebox.askyesno("Delete client", f"Delete {name}?"):
            run_safely(lambda: self.repo.delete_client(client_id))
            self.clear()
            self.app.refresh_all()

    def clear(self):
        for widget in (self.name, self.contact, self.email):
            widget.delete(0, "end")
        self.table.selection_remove(self.table.selection())


class ClientPicker(ctk.CTkOptionMenu):
    """A drop-down of client names that remembers their ids."""

    def __init__(self, parent, app):
        self.app = app
        self.ids = {}
        super().__init__(parent, values=["No clients yet"], width=220,
                         height=34, font=font(13),
                         fg_color=THEME["card"], text_color=THEME["text"],
                         button_color=THEME["line"],
                         button_hover_color=THEME["selected"])

    def refresh(self):
        clients = self.app.repo.list_clients()
        self.ids = {c.name: c.id for c in clients}
        names = list(self.ids) or ["No clients yet"]
        self.configure(values=names)
        if self.get() not in names:
            self.set(names[0])

    def client_id(self):
        if self.get() not in self.ids:
            raise ValueError("Add a client first.")
        return self.ids[self.get()]


class HoursPage(Page):
    title = "Log hours"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=28)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=16)
        self.client = ClientPicker(row, app)
        self.work_date = entry(row, "YYYY-MM-DD", 120)
        self.description = entry(row, "What did you do?", 260)
        self.hours = entry(row, "Hours", 80)
        for widget in (self.client, self.work_date, self.description,
                       self.hours):
            widget.pack(side="left", padx=(0, 10))
        buttons = ctk.CTkFrame(form, fg_color="transparent")
        buttons.pack(fill="x", padx=18, pady=(0, 16))
        button(buttons, "Log hours", self.log, primary=True).pack(
            side="left")
        button(buttons, "Delete selected", self.delete).pack(side="left",
                                                             padx=10)

        frame, self.table = make_table(
            self, [("Date", 100, "w"), ("Client", 180, "w"),
                   ("Work", 300, "w"), ("Hours", 70, "e"),
                   ("Invoice", 100, "w")], height=12)
        frame.pack(fill="both", expand=True, padx=28, pady=20)

    def refresh(self):
        self.client.refresh()
        if not self.work_date.get():
            self.work_date.insert(0, self.app.today().isoformat())
        numbers = {inv.id: inv.number for inv in self.repo.list_invoices()}
        fill_table(self.table, [
            (e.id, (f"{e.work_date:%d %b %Y}", e.client_name, e.description,
                    f"{e.hours:g}",
                    numbers.get(e.invoice_id, "Not billed")),
             "muted" if e.billed else None)
            for e in self.repo.list_entries()])

    def log(self):
        if run_safely(lambda: self.repo.log_hours(
                self.client.client_id(), self.work_date.get(),
                self.description.get(), self.hours.get())):
            self.description.delete(0, "end")
            self.hours.delete(0, "end")
            self.app.refresh_all()

    def delete(self):
        entry_id = selected_id(self.table)
        if entry_id is None:
            messagebox.showinfo("Log hours", "Choose some hours in the list.")
            return
        run_safely(lambda: self.repo.delete_entry(entry_id))
        self.app.refresh_all()


class InvoicesPage(Page):
    title = "Invoices"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=28)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=16)
        self.client = ClientPicker(row, app)
        self.client.pack(side="left", padx=(0, 10))
        button(row, "Create invoice", self.create, primary=True).pack(
            side="left")
        self.rate_note = label(row, "", 12, colour="muted")
        self.rate_note.pack(side="left", padx=14)

        frame, self.table = make_table(self, INVOICE_COLUMNS, height=11)
        frame.pack(fill="both", expand=True, padx=28, pady=(20, 10))
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=28, pady=(0, 20))
        button(buttons, "Mark as paid", self.mark_paid, primary=True).pack(
            side="left")
        button(buttons, "Mark as unpaid", self.mark_unpaid).pack(
            side="left", padx=10)
        button(buttons, "Export invoice", self.export).pack(side="left")

    def refresh(self):
        self.client.refresh()
        self.rate_note.configure(
            text=f"Uses all unbilled hours at {money(self.repo.get_rate())} "
                 f"an hour. Clients have {self.repo.get_payment_days()} "
                 "days to pay.")
        fill_table(self.table,
                   invoice_rows(self.repo.list_invoices(), self.app.today()))

    def chosen(self):
        invoice_id = selected_id(self.table)
        if invoice_id is None:
            messagebox.showinfo("Invoices", "Choose an invoice in the list.")
        return invoice_id

    def create(self):
        invoice = run_safely(lambda: self.repo.create_invoice(
            self.client.client_id(), self.app.today()))
        if invoice:
            messagebox.showinfo(
                "Invoice created",
                f"{invoice.number} for {invoice.client_name}: "
                f"{invoice.hours:g} hours, {money(invoice.total)}.")
            self.app.refresh_all()

    def mark_paid(self):
        invoice_id = self.chosen()
        if invoice_id is not None:
            run_safely(lambda: self.repo.mark_paid(invoice_id,
                                                   self.app.today()))
            self.app.refresh_all()

    def mark_unpaid(self):
        invoice_id = self.chosen()
        if invoice_id is not None:
            run_safely(lambda: self.repo.mark_unpaid(invoice_id))
            self.app.refresh_all()

    def export(self):
        invoice_id = self.chosen()
        if invoice_id is None:
            return
        invoice = self.repo.get_invoice(invoice_id)
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", initialfile=f"{invoice.number}.txt",
            filetypes=[("Text file", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as file:
                file.write(self.repo.export_invoice(invoice_id))
            messagebox.showinfo("Invoice saved", f"Saved to {path}")


class SettingsPage(Page):
    title = "Settings"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=28)
        label(form, "Hourly rate (£)", 13, True).pack(
            anchor="w", padx=18, pady=(16, 6))
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 6))
        self.rate = entry(row, "25", 120)
        self.rate.pack(side="left", padx=(0, 10))
        button(row, "Save rate", self.save, primary=True).pack(side="left")
        label(form, "New invoices use this rate. Invoices you have already "
              "sent keep their old rate.", 12, colour="muted").pack(
            anchor="w", padx=18, pady=(0, 16))

    def refresh(self):
        self.rate.delete(0, "end")
        self.rate.insert(0, f"{self.repo.get_rate():g}")

    def save(self):
        rate = run_safely(lambda: self.repo.set_rate(self.rate.get()))
        if rate:
            messagebox.showinfo("Settings", f"Hourly rate is now "
                                f"{money(rate)}.")
            self.app.refresh_all()


# ------------------------------------------------------------------- app

PAGES = [("Dashboard", DashboardPage), ("Clients", ClientsPage),
         ("Log hours", HoursPage), ("Invoices", InvoicesPage),
         ("Settings", SettingsPage)]


class FreelanceApp(ctk.CTk):
    """The main window: a sidebar on the left, a page on the right."""

    def __init__(self, repo, today=date.today):
        super().__init__()
        self.repo = repo
        self.today = today
        self.title("Freelance Manager")
        self.geometry("1150x720")
        self.minsize(1000, 640)
        self.configure(fg_color=THEME["bg"])
        style_tables(self)

        sidebar = ctk.CTkFrame(self, width=200, corner_radius=0,
                               fg_color=THEME["sidebar"], border_width=1,
                               border_color=THEME["line"])
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        title = label(sidebar, "Freelance\nManager", 20, True)
        title.configure(justify="left")
        title.pack(anchor="w", padx=20, pady=(24, 4))
        label(sidebar, "Clients, hours, invoices", 12,
              colour="muted").pack(anchor="w", padx=20, pady=(0, 20))

        holder = ctk.CTkFrame(self, fg_color=THEME["bg"], corner_radius=0)
        holder.pack(side="left", fill="both", expand=True)
        self.pages, self.nav = {}, {}
        for name, page_class in PAGES:
            self.pages[name] = page_class(holder, self)
            self.nav[name] = ctk.CTkButton(
                sidebar, text=name, anchor="w", height=38, font=font(14),
                fg_color="transparent", text_color=THEME["text"],
                hover_color=THEME["selected"],
                command=lambda n=name: self.show(n))
            self.nav[name].pack(fill="x", padx=12, pady=2)
        self.current = None
        self.show("Dashboard")

    def show(self, name):
        """Switch to a page and reload its data."""
        if self.current:
            self.pages[self.current].pack_forget()
            self.nav[self.current].configure(fg_color="transparent")
        self.current = name
        self.nav[name].configure(fg_color=THEME["selected"])
        self.pages[name].pack(fill="both", expand=True)
        self.pages[name].refresh()

    def refresh_all(self):
        """Reload every page after the data changes."""
        for page in self.pages.values():
            page.refresh()
