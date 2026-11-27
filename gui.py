"""Gib Marketer's window and screens, built with CustomTkinter.

The screens only show data and collect what the user types. All the
rules live in invoices.py and all the saving and loading in manager.py,
so the look can change without touching either (Orthogonality).
"""

from datetime import date
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from invoices import STATUSES, money, owed_by_client, totals_by_status
from sample_data import load_sample_data

ctk.set_appearance_mode("light")

APP_NAME = "Gib Marketer"

THEME = {
    "bg": "#F1F5F9",
    "card": "#FFFFFF",
    "line": "#E2E8F0",
    "text": "#0F172A",
    "muted": "#64748B",
    "accent": "#2563EB",
    "accent_hover": "#1D4ED8",
    "accent_soft": "#DBEAFE",
    "sidebar": "#0F172A",
    "sidebar_text": "#CBD5E1",
    "sidebar_hover": "#1E293B",
    "stripe": "#F8FAFC",
}

# text colour and soft background for each invoice status
STATUS = {
    "Paid": ("#15803D", "#DCFCE7"),
    "Due": ("#B45309", "#FEF3C7"),
    "Overdue": ("#B91C1C", "#FEE2E2"),
}

NAV_ICONS = {"Dashboard": "📊", "Clients": "👥", "Log hours": "⏱️",
             "Invoices": "🧾", "Settings": "⚙️"}


# --------------------------------------------------------------- helpers

def font(size=14, bold=False):
    """The one font used across the app."""
    return ctk.CTkFont(family="Segoe UI", size=size,
                       weight="bold" if bold else "normal")


def card(parent, **kwargs):
    """A white panel with rounded corners and a thin border."""
    return ctk.CTkFrame(parent, fg_color=THEME["card"], corner_radius=14,
                        border_width=1, border_color=THEME["line"], **kwargs)


def label(parent, text, size=14, bold=False, colour=None, **kwargs):
    return ctk.CTkLabel(parent, text=text, font=font(size, bold),
                        text_color=colour or THEME["text"], **kwargs)


def button(parent, text, command, primary=False, width=140):
    """A blue (main action) or white (other action) button."""
    style = dict(fg_color=THEME["accent"], hover_color=THEME["accent_hover"],
                 text_color="#FFFFFF", font=font(13, True))
    if not primary:
        style = dict(fg_color=THEME["card"], hover_color=THEME["bg"],
                     text_color=THEME["text"], font=font(13),
                     border_width=1, border_color=THEME["line"])
    return ctk.CTkButton(parent, text=text, command=command, width=width,
                         height=36, corner_radius=8, **style)


def entry(parent, placeholder="", width=200):
    return ctk.CTkEntry(parent, placeholder_text=placeholder, width=width,
                        height=36, corner_radius=8, font=font(13),
                        border_color=THEME["line"], fg_color=THEME["card"])


def field(parent, title, widget_factory, column):
    """A small grey title with an input underneath, placed in a grid."""
    box = ctk.CTkFrame(parent, fg_color="transparent")
    box.grid(row=0, column=column, sticky="w", padx=(0, 12))
    label(box, title, 12, colour=THEME["muted"]).pack(anchor="w")
    widget = widget_factory(box)
    widget.pack(anchor="w")
    return widget


def style_tables(root):
    """Make every ttk table match the app's look."""
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Treeview", font=("Segoe UI", 11), rowheight=36,
                    background=THEME["card"], fieldbackground=THEME["card"],
                    foreground=THEME["text"], borderwidth=0, relief="flat")
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"),
                    background=THEME["card"], foreground=THEME["muted"],
                    relief="flat", borderwidth=0, padding=(6, 8))
    style.map("Treeview.Heading", background=[("active", THEME["card"])])
    style.map("Treeview", background=[("selected", THEME["accent_soft"])],
              foreground=[("selected", THEME["text"])])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])


def make_table(parent, columns, height=10):
    """A table. columns is a list of (heading, width, align)."""
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    names = [name for name, _, _ in columns]
    table = ttk.Treeview(frame, columns=names, show="headings",
                         height=height, selectmode="browse")
    for name, width, align in columns:
        table.heading(name, text=name.upper(), anchor=align)
        table.column(name, width=width, minwidth=width, anchor=align,
                     stretch=True)
    for status, (text_colour, background) in STATUS.items():
        table.tag_configure(status, foreground=text_colour,
                            background=background)
    table.tag_configure("stripe", background=THEME["stripe"])
    table.tag_configure("muted", foreground=THEME["muted"])
    scroll = ctk.CTkScrollbar(frame, command=table.yview, width=12)
    table.configure(yscrollcommand=scroll.set)
    table.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return frame, table


def fill_table(table, rows):
    """Replace a table's rows. rows is a list of (id, values, tags)."""
    table.delete(*table.get_children())
    for number, (row_id, values, tags) in enumerate(rows):
        tags = tuple(tags or ())
        if not any(tag in STATUS for tag in tags) and number % 2:
            tags += ("stripe",)
        table.insert("", "end", iid=str(row_id), values=values, tags=tags)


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


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def status_text(invoice, today):
    """What the Status column says, for example "● Overdue · 12 days"."""
    status = invoice.status(today)
    if status == "Overdue":
        return f"●  Overdue · {plural(invoice.days_late(today), 'day')} late"
    if status == "Paid":
        return f"●  Paid {invoice.paid_date:%d %b}"
    return f"●  Due {invoice.due_date:%d %b}"


INVOICE_COLUMNS = [("No.", 80, "w"), ("Client", 180, "w"),
                   ("Issued", 90, "w"), ("Hours", 60, "e"),
                   ("Total", 100, "e"), ("Status", 200, "w")]


def invoice_rows(invoices, today):
    return [(inv.id, (inv.number, inv.client_name, f"{inv.issue_date:%d %b}",
                      f"{inv.hours:g}", money(inv.total),
                      status_text(inv, today)), (inv.status(today),))
            for inv in invoices]


# ----------------------------------------------------------------- pages

class Page(ctk.CTkFrame):
    """Base class for the screens on the right of the sidebar."""

    title = ""
    subtitle = ""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=THEME["bg"], corner_radius=0)
        self.app = app
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=30, pady=(26, 18))
        titles = ctk.CTkFrame(self.header, fg_color="transparent")
        titles.pack(side="left")
        label(titles, self.title, 26, True).pack(anchor="w")
        label(titles, self.subtitle, 13, colour=THEME["muted"]).pack(
            anchor="w")
        self.date_label = label(self.header, "", 13, colour=THEME["muted"])
        self.date_label.pack(side="right", anchor="n", pady=6)

    @property
    def repo(self):
        return self.app.repo

    def refresh(self):
        """Reload the data shown on this page."""
        self.date_label.configure(
            text=f"📅  {self.app.today():%A %d %B %Y}")


class StatCard(ctk.CTkFrame):
    """One number on the dashboard, with a coloured icon."""

    def __init__(self, parent, title, icon, colour, soft):
        super().__init__(parent, fg_color=THEME["card"], corner_radius=14,
                         border_width=1, border_color=THEME["line"])
        chip = ctk.CTkLabel(self, text=icon, width=46, height=46,
                            corner_radius=12, fg_color=soft,
                            font=font(20))
        chip.grid(row=0, column=0, rowspan=3, padx=(16, 12), pady=16)
        label(self, title, 12, colour=THEME["muted"]).grid(
            row=0, column=1, sticky="sw", pady=(14, 0))
        self.value = label(self, "-", 22, True, colour)
        self.value.grid(row=1, column=1, sticky="w")
        self.note = label(self, "", 11, colour=THEME["muted"])
        self.note.grid(row=2, column=1, sticky="nw", pady=(0, 12))


class DashboardPage(Page):
    title = "Dashboard"
    subtitle = "How your freelance business is doing"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.sample_button = button(self.header, "✨  Load sample data",
                                    self.load_sample, primary=True,
                                    width=170)
        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.pack(fill="x", padx=30)
        self.owed = StatCard(cards, "Owed to you", "💷", THEME["text"],
                             THEME["accent_soft"])
        self.overdue = StatCard(cards, "Overdue", "⏰", STATUS["Overdue"][0],
                                STATUS["Overdue"][1])
        self.hours = StatCard(cards, "Hours this month", "⏱️",
                              THEME["text"], "#EDE9FE")
        self.paid = StatCard(cards, "Paid this month", "✅",
                             STATUS["Paid"][0], STATUS["Paid"][1])
        for column, stat in enumerate((self.owed, self.overdue, self.hours,
                                       self.paid)):
            cards.grid_columnconfigure(column, weight=1, uniform="stat")
            stat.grid(row=0, column=column, sticky="ew",
                      padx=(0 if column == 0 else 14, 0))

        lower = ctk.CTkFrame(self, fg_color="transparent")
        lower.pack(fill="both", expand=True, padx=30, pady=20)
        lower.grid_columnconfigure(0, weight=3)
        lower.grid_columnconfigure(1, weight=2)
        lower.grid_rowconfigure(0, weight=1)

        recent = card(lower)
        recent.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        label(recent, "Recent invoices", 16, True).pack(anchor="w", padx=20,
                                                        pady=(16, 8))
        frame, self.table = make_table(
            recent, [("No.", 80, "w"), ("Client", 160, "w"),
                     ("Total", 90, "e"), ("Status", 190, "w")], height=8)
        frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.empty = label(recent, "No invoices yet. Add a client, log some "
                           "hours,\nthen create your first invoice.", 13,
                           colour=THEME["muted"], justify="center")

        self.owers = card(lower)
        self.owers.grid(row=0, column=1, sticky="nsew")
        label(self.owers, "Who owes you", 16, True).pack(
            anchor="w", padx=20, pady=(16, 4))
        label(self.owers, "Unpaid invoices by client", 12,
              colour=THEME["muted"]).pack(anchor="w", padx=20, pady=(0, 10))
        self.bars = ctk.CTkFrame(self.owers, fg_color="transparent")
        self.bars.pack(fill="both", expand=True, padx=20, pady=(0, 16))

    def refresh(self):
        super().refresh()
        today = self.app.today()
        summary = self.repo.summary(today)
        invoices = self.repo.list_invoices()
        unpaid = sum(1 for inv in invoices if not inv.paid)
        self.owed.value.configure(text=money(summary.owed))
        self.owed.note.configure(text=plural(unpaid, "unpaid invoice"))
        self.overdue.value.configure(text=money(summary.overdue))
        self.overdue.note.configure(
            text=f"{plural(summary.overdue_count, 'invoice')} late"
            if summary.overdue_count else "Nothing late")
        self.hours.value.configure(text=f"{summary.hours_this_month:g}")
        self.hours.note.configure(text=f"{today:%B}")
        self.paid.value.configure(text=money(summary.paid_this_month))
        self.paid.note.configure(text=f"{today:%B}")
        fill_table(self.table, [
            (row_id, (values[0], values[1], values[4], values[5]), tags)
            for row_id, values, tags in invoice_rows(invoices[:8], today)])
        if invoices:
            self.empty.pack_forget()
        else:
            self.empty.pack(pady=(0, 30))
        if summary.client_count == 0:
            self.sample_button.pack(side="right", padx=(0, 16))
        else:
            self.sample_button.pack_forget()
        self.draw_bars(owed_by_client(invoices))

    def draw_bars(self, owed):
        """One bar per client: the longer the bar, the more they owe."""
        for widget in self.bars.winfo_children():
            widget.destroy()
        if not owed:
            label(self.bars, "🎉  Everyone has paid", 14,
                  colour=STATUS["Paid"][0]).pack(pady=30)
            return
        biggest = owed[0][1]
        for name, amount in owed[:6]:
            row = ctk.CTkFrame(self.bars, fg_color="transparent")
            row.pack(fill="x", pady=(0, 12))
            label(row, name, 13).pack(side="left")
            label(row, money(amount), 13, True).pack(side="right")
            bar = ctk.CTkProgressBar(self.bars, height=10, corner_radius=5,
                                     fg_color=THEME["bg"],
                                     progress_color=THEME["accent"])
            bar.set(amount / biggest)
            bar.pack(fill="x", pady=(0, 14))

    def load_sample(self):
        if run_safely(lambda: load_sample_data(self.repo,
                                               self.app.today())):
            self.app.refresh_all()


class ClientsPage(Page):
    title = "Clients"
    subtitle = "The businesses you work for"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=30)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(16, 12))
        self.name = field(row, "Business name",
                          lambda box: entry(box, "Rock Café", 220), 0)
        self.contact = field(row, "Contact person",
                             lambda box: entry(box, "Daniel Ward", 190), 1)
        self.email = field(row, "Email",
                           lambda box: entry(box, "name@example.com", 240),
                           2)
        buttons = ctk.CTkFrame(form, fg_color="transparent")
        buttons.pack(fill="x", padx=20, pady=(0, 18))
        button(buttons, "＋  Add client", self.add, primary=True).pack(
            side="left")
        button(buttons, "Save changes", self.update).pack(side="left",
                                                          padx=10)
        button(buttons, "Delete", self.delete, width=100).pack(side="left")
        button(buttons, "Clear", self.clear, width=100).pack(
            side="left", padx=10)

        panel = card(self)
        panel.pack(fill="both", expand=True, padx=30, pady=20)
        frame, self.table = make_table(
            panel, [("Business", 220, "w"), ("Contact", 170, "w"),
                    ("Email", 250, "w"), ("Unbilled hours", 120, "e")],
            height=10)
        frame.pack(fill="both", expand=True, padx=16, pady=16)
        self.table.bind("<<TreeviewSelect>>", self.on_select)

    def refresh(self):
        super().refresh()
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

    def __init__(self, parent, app, width=220):
        self.app = app
        self.ids = {}
        super().__init__(parent, values=["No clients yet"], width=width,
                         height=36, corner_radius=8, font=font(13),
                         dropdown_font=font(13), fg_color=THEME["card"],
                         text_color=THEME["text"],
                         button_color=THEME["accent_soft"],
                         button_hover_color=THEME["line"])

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
    subtitle = "Record the work you do for each client"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=30)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=18)
        self.client = field(row, "Client",
                            lambda box: ClientPicker(box, app, 200), 0)
        self.work_date = field(row, "Date",
                               lambda box: entry(box, "YYYY-MM-DD", 120), 1)
        self.description = field(
            row, "What did you do?",
            lambda box: entry(box, "Instagram posts", 250), 2)
        self.hours = field(row, "Hours", lambda box: entry(box, "2.5", 70),
                           3)
        add = button(row, "Log hours", self.log, primary=True, width=110)
        add.grid(row=0, column=4, sticky="s")

        panel = card(self)
        panel.pack(fill="both", expand=True, padx=30, pady=20)
        top = ctk.CTkFrame(panel, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(16, 6))
        label(top, "Your hours", 16, True).pack(side="left")
        button(top, "Delete selected", self.delete).pack(side="right")
        self.unbilled = label(top, "", 12, colour=THEME["muted"])
        self.unbilled.pack(side="right", padx=14)
        frame, self.table = make_table(
            panel, [("Date", 110, "w"), ("Client", 170, "w"),
                    ("Work", 290, "w"), ("Hours", 70, "e"),
                    ("Invoice", 110, "w")], height=9)
        frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    def refresh(self):
        super().refresh()
        self.client.refresh()
        if not self.work_date.get():
            self.work_date.insert(0, self.app.today().isoformat())
        numbers = {inv.id: inv.number for inv in self.repo.list_invoices()}
        entries = self.repo.list_entries()
        waiting = sum(e.hours for e in entries if not e.billed)
        self.unbilled.configure(text=f"{waiting:g} hours not billed yet")
        fill_table(self.table, [
            (e.id, (f"{e.work_date:%d %b %Y}", e.client_name, e.description,
                    f"{e.hours:g}",
                    numbers.get(e.invoice_id, "○  Not billed")),
             ("muted",) if e.billed else None)
            for e in entries])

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


FILTERS = {"All": None, "Paid": ("Paid",), "Due": ("Due",),
           "Overdue": ("Overdue",), "Unpaid": ("Due", "Overdue")}

# what each status means, shown on the Invoices page
STATUS_MEANING = {"Paid": "The client has paid",
                  "Due": "Not paid yet, but not late",
                  "Overdue": "Not paid, and past the due date"}


class StatusBox(ctk.CTkFrame):
    """A coloured box with how many invoices have one status.

    Clicking it shows only those invoices in the table.
    """

    def __init__(self, parent, status, on_click):
        text_colour, background = STATUS[status]
        super().__init__(parent, fg_color=background, corner_radius=12,
                         border_width=1, border_color=text_colour,
                         cursor="hand2")
        self.title = label(self, f"●  {status}", 15, True, text_colour)
        self.title.pack(anchor="w", padx=16, pady=(10, 0))
        self.count = label(self, "", 20, True, text_colour)
        self.count.pack(anchor="w", padx=16)
        self.meaning = label(self, STATUS_MEANING[status], 11,
                             colour=text_colour)
        self.meaning.pack(anchor="w", padx=16, pady=(0, 10))
        for widget in (self, self.title, self.count, self.meaning):
            widget.bind("<Button-1>", lambda _event: on_click(status))

    def show(self, count, amount):
        self.count.configure(text=f"{plural(count, 'invoice')}  ·  "
                                  f"{money(amount)}")


class InvoicesPage(Page):
    title = "Invoices"
    subtitle = "Bill your clients and track who has paid"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=30)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=18)
        self.client = field(row, "Client",
                            lambda box: ClientPicker(box, app), 0)
        button(row, "🧾  Create invoice", self.create, primary=True,
               width=160).grid(row=0, column=1, sticky="s")
        self.rate_note = label(row, "", 12, colour=THEME["muted"],
                               justify="left")
        self.rate_note.grid(row=0, column=2, sticky="s", padx=16, pady=2)

        boxes = ctk.CTkFrame(self, fg_color="transparent")
        boxes.pack(fill="x", padx=30, pady=(16, 0))
        self.status_boxes = {}
        for column, status in enumerate(STATUSES):
            boxes.grid_columnconfigure(column, weight=1, uniform="status")
            box = StatusBox(boxes, status, self.set_filter)
            box.grid(row=0, column=column, sticky="ew",
                     padx=(0 if column == 0 else 14, 0))
            self.status_boxes[status] = box

        panel = card(self)
        panel.pack(fill="both", expand=True, padx=30, pady=(16, 12))
        top = ctk.CTkFrame(panel, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(14, 6))
        self.table_title = label(top, "All invoices", 16, True)
        self.table_title.pack(side="left")
        self.filter_name = "All"
        self.filter = ctk.CTkSegmentedButton(
            top, values=list(FILTERS),
            command=lambda value: self.set_filter(value.split(" (")[0]),
            font=font(12), height=32, selected_color=THEME["accent"],
            selected_hover_color=THEME["accent_hover"],
            unselected_color=THEME["bg"], unselected_hover_color=THEME["line"],
            fg_color=THEME["bg"], text_color=THEME["text"])
        self.filter.pack(side="right")
        frame, self.table = make_table(panel, INVOICE_COLUMNS, height=6)
        frame.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=30, pady=(0, 22))
        button(buttons, "✔  Mark as paid", self.mark_paid, primary=True,
               width=150).pack(side="left")
        button(buttons, "Mark as unpaid", self.mark_unpaid).pack(
            side="left", padx=10)
        button(buttons, "⬇  Export invoice", self.export, width=150).pack(
            side="left")

    def refresh(self):
        super().refresh()
        self.client.refresh()
        self.rate_note.configure(
            text=f"Bills all unbilled hours at {money(self.repo.get_rate())} "
                 f"an hour.\nClients have {self.repo.get_payment_days()} "
                 "days to pay.")
        today = self.app.today()
        every = self.repo.list_invoices()
        totals = totals_by_status(every, today)
        for status, box in self.status_boxes.items():
            box.show(*totals[status])

        counts = {name: len(every) if wanted is None else
                  sum(totals[status][0] for status in wanted)
                  for name, wanted in FILTERS.items()}
        names = [f"{name} ({counts[name]})" for name in FILTERS]
        self.filter.configure(values=names)
        self.filter.set(names[list(FILTERS).index(self.filter_name)])
        title = "All invoices" if self.filter_name == "All" else \
            f"{self.filter_name} invoices"
        self.table_title.configure(text=title)

        wanted = FILTERS[self.filter_name]
        invoices = [inv for inv in every
                    if wanted is None or inv.status(today) in wanted]
        fill_table(self.table, invoice_rows(invoices, today))

    def set_filter(self, name):
        """Show only invoices with this status (or "All")."""
        self.filter_name = name
        self.refresh()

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
    subtitle = "Your rate and payment terms"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        form = card(self)
        form.pack(fill="x", padx=30)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(18, 8))
        self.rate = field(row, "Hourly rate (£)",
                          lambda box: entry(box, "25", 120), 0)
        button(row, "Save rate", self.save, primary=True).grid(
            row=0, column=1, sticky="s")
        label(form, "New invoices use this rate. Invoices you have already "
              "sent keep their old rate.", 12,
              colour=THEME["muted"]).pack(anchor="w", padx=20, pady=(0, 18))

        about = card(self)
        about.pack(fill="x", padx=30, pady=20)
        label(about, f"About {APP_NAME}", 16, True).pack(anchor="w", padx=20,
                                                         pady=(16, 4))
        self.terms = label(about, "", 13, colour=THEME["muted"],
                           justify="left")
        self.terms.pack(anchor="w", padx=20, pady=(0, 18))

    def refresh(self):
        super().refresh()
        self.rate.delete(0, "end")
        self.rate.insert(0, f"{self.repo.get_rate():g}")
        self.terms.configure(
            text=f"Clients have {self.repo.get_payment_days()} days to pay "
                 "each invoice.\nYour data is saved in freelance.db, next to "
                 "the app.")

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
    """The main window: a dark sidebar on the left, a page on the right."""

    def __init__(self, repo, today=date.today):
        super().__init__()
        self.repo = repo
        self.today = today
        self.title(APP_NAME)
        self.geometry("1200x760")
        self.minsize(1080, 680)
        self.configure(fg_color=THEME["bg"])
        style_tables(self)

        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0,
                               fg_color=THEME["sidebar"])
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(26, 30))
        ctk.CTkLabel(brand, text="GM", width=42, height=42, corner_radius=10,
                     fg_color=THEME["accent"], text_color="#FFFFFF",
                     font=font(16, True)).pack(side="left")
        names = ctk.CTkFrame(brand, fg_color="transparent")
        names.pack(side="left", padx=12)
        label(names, APP_NAME, 17, True, colour="#FFFFFF").pack(anchor="w")
        label(names, "Freelance manager", 11,
              colour=THEME["sidebar_text"]).pack(anchor="w")

        label(sidebar, "MENU", 10, True, colour="#64748B").pack(
            anchor="w", padx=26, pady=(0, 6))
        holder = ctk.CTkFrame(self, fg_color=THEME["bg"], corner_radius=0)
        holder.pack(side="left", fill="both", expand=True)
        self.pages, self.nav = {}, {}
        for name, page_class in PAGES:
            self.pages[name] = page_class(holder, self)
            self.nav[name] = ctk.CTkButton(
                sidebar, text=f"{NAV_ICONS[name]}   {name}", anchor="w",
                height=42, corner_radius=10, font=font(14),
                fg_color="transparent", text_color=THEME["sidebar_text"],
                hover_color=THEME["sidebar_hover"],
                command=lambda n=name: self.show(n))
            self.nav[name].pack(fill="x", padx=14, pady=3)

        self.rate_badge = label(sidebar, "", 11, colour="#94A3B8",
                                justify="left")
        self.rate_badge.pack(side="bottom", anchor="w", padx=26, pady=22)
        self.current = None
        self.show("Dashboard")

    def show(self, name):
        """Switch to a page and reload its data."""
        if self.current:
            self.pages[self.current].pack_forget()
            self.nav[self.current].configure(
                fg_color="transparent", text_color=THEME["sidebar_text"])
        self.current = name
        self.nav[name].configure(fg_color=THEME["accent"],
                                 text_color="#FFFFFF")
        self.pages[name].pack(fill="both", expand=True)
        self.pages[name].refresh()
        self.update_badge()

    def update_badge(self):
        self.rate_badge.configure(
            text=f"Rate  {money(self.repo.get_rate())} / hour\n"
                 f"Terms  {self.repo.get_payment_days()} days")

    def refresh_all(self):
        """Reload every page after the data changes."""
        for page in self.pages.values():
            page.refresh()
        self.update_badge()
