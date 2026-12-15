"""Grocery List and Spend Tracker (standard library only, no pip install)."""
import csv
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import ttk, messagebox

FOLDER = Path(__file__).resolve().parent
FILES = {
    "items": (FOLDER / "items.csv", ["name", "category", "price"]),
    "list": (FOLDER / "shopping_list.csv", ["name", "category", "price", "qty"]),
    "history": (FOLDER / "history.csv", ["date", "name", "category", "qty", "paid"]),
}
CATEGORIES = ["Vegetables", "Fruits", "Dairy", "Grains", "Snacks",
              "Beverages", "Toiletries", "Other"]
COLORS = ["#2e7d32", "#ef6c00", "#1565c0", "#c9a227",
          "#8e24aa", "#00838f", "#c62828", "#6d4c41"]
STARTER = [("Milk 1L", "Dairy", 60), ("Rice 1kg", "Grains", 65),
           ("Tomato 1kg", "Vegetables", 40), ("Banana dozen", "Fruits", 60),
           ("Biscuits", "Snacks", 30), ("Soap", "Toiletries", 40)]


def load(key):
    path, fields = FILES[key]
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(key, rows):
    path, fields = FILES[key]
    try:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    except PermissionError:
        messagebox.showerror("Cannot save", f"Close {path.name} in Excel and try again.")


def positive(text):
    try:
        value = float(text)
    except ValueError:
        value = 0
    if not 0 < value < 1_000_000:
        messagebox.showwarning("Check the value", "Enter a number greater than 0.")
        return None
    return value


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Grocery List and Spend Tracker")
        self.geometry("820x560")
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TButton", padding=6)
        style.configure("Treeview", rowheight=26)

        if not FILES["items"][0].exists():
            save("items", [dict(name=n, category=c, price=p) for n, c, p in STARTER])
        self.items = load("items")
        self.cart = load("list")
        self.history = load("history")

        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=8, pady=8)
        pages = []
        for title in ("Items", "Shopping List", "Monthly Spend", "Weekly Suggestions"):
            page = ttk.Frame(tabs, padding=10)
            tabs.add(page, text=title)
            pages.append(page)
        self.build_items(pages[0])
        self.build_list(pages[1])
        self.build_spend(pages[2])
        self.build_suggest(pages[3])
        self.refresh()

    def table(self, parent, columns):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=10)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=140, anchor="center")
        tree.pack(fill="both", expand=True, pady=8)
        return tree

    def field(self, parent, label, widget):
        ttk.Label(parent, text=label).pack(side="left", padx=(0, 4))
        widget.pack(side="left", padx=(0, 10))
        return widget

    # ---------- Items ----------
    def build_items(self, page):
        form = ttk.Frame(page)
        form.pack(fill="x")
        self.name = self.field(form, "Name", ttk.Entry(form, width=18))
        self.category = self.field(form, "Category", ttk.Combobox(
            form, values=CATEGORIES, width=13, state="readonly"))
        self.category.set(CATEGORIES[0])
        self.price = self.field(form, "Usual price ₹", ttk.Entry(form, width=8))
        ttk.Button(form, text="Save item", command=self.save_item).pack(side="left")
        self.item_table = self.table(page, ("Name", "Category", "Price ₹"))
        bar = ttk.Frame(page)
        bar.pack(fill="x")
        self.qty = self.field(bar, "Quantity", ttk.Spinbox(bar, from_=1, to=99, width=5))
        self.qty.set(1)
        ttk.Button(bar, text="Add to shopping list", command=self.add_selected).pack(side="left")
        ttk.Button(bar, text="Delete item", command=self.delete_item).pack(side="right")

    def save_item(self):
        name = self.name.get().strip()
        if not name:
            messagebox.showwarning("Missing name", "Enter the item name.")
            return
        price = positive(self.price.get())
        if price is None:
            return
        self.items = [i for i in self.items if i["name"].lower() != name.lower()]
        self.items.append(dict(name=name, category=self.category.get(), price=price))
        save("items", self.items)
        self.name.delete(0, "end")
        self.price.delete(0, "end")
        self.refresh()

    def delete_item(self):
        chosen = {int(i) for i in self.item_table.selection()}
        if chosen and messagebox.askyesno("Delete", "Delete the selected item(s)?"):
            self.items = [x for n, x in enumerate(self.items) if n not in chosen]
            save("items", self.items)
            self.refresh()

    def add_to_cart(self, item, qty):
        for row in self.cart:
            if row["name"] == item["name"]:
                row["qty"] = float(row["qty"]) + qty
                break
        else:
            self.cart.append(dict(name=item["name"], category=item["category"],
                                  price=item["price"], qty=qty))
        save("list", self.cart)

    def add_selected(self):
        qty = positive(self.qty.get())
        if qty is None:
            return
        if not self.item_table.selection():
            messagebox.showinfo("Select an item", "Click an item in the table first.")
            return
        for i in self.item_table.selection():
            self.add_to_cart(self.items[int(i)], qty)
        self.refresh()

    # ---------- Shopping list ----------
    def build_list(self, page):
        self.total = ttk.Label(page, font=("Segoe UI", 14, "bold"))
        self.total.pack(anchor="w")
        self.cart_table = self.table(page, ("Name", "Category", "Qty", "Estimate ₹"))
        self.cart_table.bind("<<TreeviewSelect>>", self.fill_paid)
        bar = ttk.Frame(page)
        bar.pack(fill="x")
        self.paid = self.field(bar, "Real total paid ₹", ttk.Entry(bar, width=10))
        ttk.Button(bar, text="Mark bought", command=self.mark_bought).pack(side="left")
        ttk.Button(bar, text="Remove from list", command=self.remove).pack(side="right")

    def fill_paid(self, _event):
        chosen = self.cart_table.selection()
        if chosen:
            row = self.cart[int(chosen[0])]
            self.paid.delete(0, "end")
            self.paid.insert(0, f"{float(row['price']) * float(row['qty']):.2f}")

    def mark_bought(self):
        chosen = self.cart_table.selection()
        if len(chosen) != 1:
            messagebox.showinfo("Select one item", "Select one item to mark as bought.")
            return
        paid = positive(self.paid.get())
        if paid is None:
            return
        row = self.cart.pop(int(chosen[0]))
        self.history.append(dict(date=date.today().isoformat(), name=row["name"],
                                 category=row["category"], qty=row["qty"], paid=paid))
        save("history", self.history)
        save("list", self.cart)
        self.paid.delete(0, "end")
        self.refresh()

    def remove(self):
        chosen = {int(i) for i in self.cart_table.selection()}
        self.cart = [x for n, x in enumerate(self.cart) if n not in chosen]
        save("list", self.cart)
        self.refresh()

    # ---------- Monthly spend ----------
    def build_spend(self, page):
        bar = ttk.Frame(page)
        bar.pack(fill="x")
        self.month = self.field(bar, "Month", ttk.Combobox(bar, width=10, state="readonly"))
        self.month.bind("<<ComboboxSelected>>", lambda e: self.draw_chart())
        self.chart = tk.Canvas(page, bg="white", highlightthickness=0)
        self.chart.pack(fill="both", expand=True, pady=8)

    def draw_chart(self):
        totals = {}
        for row in self.history:
            if row["date"].startswith(self.month.get()):
                totals[row["category"]] = totals.get(row["category"], 0) + float(row["paid"])
        c = self.chart
        c.delete("all")
        total = sum(totals.values())
        if not total:
            c.create_text(380, 180, text="No purchases yet. Mark an item as bought.")
            return
        start = 90
        ranked = sorted(totals.items(), key=lambda kv: -kv[1])
        for n, (category, amount) in enumerate(ranked):
            color = COLORS[n % len(COLORS)]
            extent = amount / total * 360
            if len(ranked) == 1:
                c.create_oval(40, 30, 360, 350, fill=color, outline="white")
            else:
                c.create_arc(40, 30, 360, 350, start=start, extent=-extent,
                             fill=color, outline="white")
            start -= extent
            y = 70 + n * 30
            c.create_rectangle(400, y - 8, 416, y + 8, fill=color, outline="")
            c.create_text(426, y, anchor="w",
                          text=f"{category}: ₹{amount:.2f} ({amount / total:.0%})")
        c.create_text(400, 35, anchor="w", text=f"Total spent: ₹{total:.2f}",
                      font=("Segoe UI", 14, "bold"))

    # ---------- Weekly suggestions ----------
    def build_suggest(self, page):
        ttk.Label(page, text="Items bought in at least 2 of the last 4 weeks").pack(anchor="w")
        self.suggest_table = self.table(page, ("Name", "Weeks bought (of 4)", "Last paid per unit ₹"))
        ttk.Button(page, text="Add all to shopping list",
                   command=self.add_suggestions).pack(anchor="w")

    def suggestions(self):
        weeks, last = {}, {}
        for row in sorted(self.history, key=lambda r: r["date"]):
            age = (date.today() - date.fromisoformat(row["date"])).days
            if 0 <= age < 28:
                weeks.setdefault(row["name"], set()).add(age // 7)
                last[row["name"]] = dict(
                    name=row["name"], category=row["category"],
                    price=round(float(row["paid"]) / float(row["qty"]), 2))
        return [(last[n], len(w)) for n, w in weeks.items() if len(w) >= 2]

    def add_suggestions(self):
        listed = {r["name"] for r in self.cart}
        new = [item for item, _ in self.suggestions() if item["name"] not in listed]
        for item in new:
            self.add_to_cart(item, 1)
        self.refresh()
        messagebox.showinfo("Suggestions", f"Added {len(new)} item(s) to the list.")

    # ---------- Refresh all tabs ----------
    def refresh(self):
        for tree in (self.item_table, self.cart_table, self.suggest_table):
            tree.delete(*tree.get_children())
        for n, i in enumerate(self.items):
            self.item_table.insert("", "end", iid=n, values=(
                i["name"], i["category"], f"{float(i['price']):.2f}"))
        total = 0
        for n, r in enumerate(self.cart):
            cost = float(r["price"]) * float(r["qty"])
            total += cost
            self.cart_table.insert("", "end", iid=n, values=(
                r["name"], r["category"], f"{float(r['qty']):g}", f"{cost:.2f}"))
        self.total.config(text=f"Estimated total: ₹{total:.2f}")
        for item, count in self.suggestions():
            self.suggest_table.insert("", "end", values=(item["name"], count, item["price"]))
        months = sorted({r["date"][:7] for r in self.history}
                        | {date.today().isoformat()[:7]}, reverse=True)
        self.month.config(values=months)
        if not self.month.get():
            self.month.set(months[0])
        self.draw_chart()


if __name__ == "__main__":
    App().mainloop()