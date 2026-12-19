import os
import sqlite3
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from tkcalendar import DateEntry
from auth import connect, current_user, init_database


# --- database setup ---
def setup_database():
    conn = sqlite3.connect("cashbook.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            description TEXT,
            amount REAL,
            type TEXT,
            user_id INTEGER
        )
    """)
    conn.commit()
    conn.close()


# --- main cashbook class ---
class DATA:

    def __init__(self, root, on_back=None):
        self.root = root
        self.on_back = on_back

        if hasattr(root, "title") and callable(getattr(root, "title")):
            try:
                self.root.title("Digital Cash Book - Add Entry")
            except Exception:
                pass
        if hasattr(root, "state") and callable(getattr(root, "state")):
            try:
                self.root.state("zoomed")
            except Exception:
                pass
        if hasattr(root, "config") and callable(getattr(root, "config")):
            try:
                self.root.config(bg="#f4f6f9")
            except Exception:
                pass

        init_database()
        setup_database()
        
        self.user = current_user()
        if not self.user:
            messagebox.showerror("Login required", "Please login before adding transactions.")
            if hasattr(self.root, "destroy"):
                self.root.destroy()
            return

        self.container = tk.Frame(root, bg="#f4f6f9")
        self.container.pack(fill="both", expand=True)

        # --- heading and button frame ---
        header_frame = tk.Frame(self.container, bg="#f4f6f9")
        header_frame.pack(fill="x", padx=20, pady=10)

        # back button
        btn_back = tk.Button(
            header_frame,
            text="← Back",
            command=self.go_back_to_main,
            bg="#e0e0e0",
            fg="#333333",
            font=("Arial", 10, "bold"),
            bd=0,
            padx=10,
            pady=5,
            cursor="hand2",
        )
        btn_back.pack(side="left")

        title_label = tk.Label(
            header_frame,
            text="DATA CREST",
            font=("Arial", 18, "bold"),
            bg="#f4f6f9",
            fg="#333333",
        )
        title_label.pack(side="left", expand=True, padx=(0, 50))

        # --- balance frame ---
        balance_frame = tk.Frame(self.container, bg="#ffffff", bd=2, relief="groove")
        balance_frame.pack(fill="x", padx=20, pady=5)

        self.lbl_total_in = tk.Label(
            balance_frame,
            text="Total In: ₹0.0",
            font=("Arial", 11, "bold"),
            fg="green",
            bg="#ffffff",
        )
        self.lbl_total_in.pack(side="left", padx=20, pady=10)

        self.lbl_total_out = tk.Label(
            balance_frame,
            text="Total Out: ₹0.0",
            font=("Arial", 11, "bold"),
            fg="red",
            bg="#ffffff",
        )
        self.lbl_total_out.pack(side="left", padx=20, pady=10)

        self.lbl_balance = tk.Label(
            balance_frame,
            text="Net Balance: ₹0.0",
            font=("Arial", 11, "bold"),
            fg="blue",
            bg="#ffffff",
        )
        self.lbl_balance.pack(side="right", padx=20, pady=10)

        # --- input frame ---
        input_frame = tk.Frame(self.container, bg="#f4f6f9")
        input_frame.pack(pady=10)

        # date
        tk.Label(
            input_frame,
            text="Date (DD-MM-YYYY):",
            bg="#f4f6f9",
            font=("Arial", 10),
        ).grid(row=0, column=0, padx=5, sticky="w")

        self.ent_date = DateEntry(
            input_frame,
            width=15,
            font=("Arial", 11),
            date_pattern="dd-mm-yyyy",
            background="darkblue",
            foreground="white",
        )
        self.ent_date.grid(row=0, column=1, padx=5, pady=5)

        # description 
        tk.Label(
            input_frame, text="Description:", bg="#f4f6f9", font=("Arial", 10)
        ).grid(row=0, column=2, padx=5, sticky="w")
        self.ent_desc = tk.Entry(input_frame, font=("Arial", 10), width=20)
        self.ent_desc.grid(row=0, column=3, padx=5, pady=5)

        # amount
        tk.Label(
            input_frame, text="Amount (₹):", bg="#f4f6f9", font=("Arial", 10)
        ).grid(row=1, column=0, padx=5, sticky="w")
        self.ent_amount = tk.Entry(input_frame, font=("Arial", 10), width=15)
        self.ent_amount.grid(row=1, column=1, padx=5, pady=5)

        # --- Dropdown ની જગ્યાએ Cash In અને Cash Out માટે અલગ બટન્સ ---
        btn_frame_type = tk.Frame(input_frame, bg="#f4f6f9")
        btn_frame_type.grid(row=1, column=2, columnspan=2, padx=5, pady=5, sticky="w")

        # Light Green Button for Cash In
        self.btn_cash_in = tk.Button(
            btn_frame_type,
            text="Cash In",
            command=lambda: self.add_transaction("Cash In"),
            bg="#d4edda",  # Light Green
            fg="#155724",
            font=("Arial", 10, "bold"),
            width=10,
            cursor="hand2"
        )
        self.btn_cash_in.pack(side="left", padx=2)

        # Light Red Button for Cash Out
        self.btn_cash_out = tk.Button(
            btn_frame_type,
            text="Cash Out",
            command=lambda: self.add_transaction("Cash Out"),
            bg="#f8d7da",  # Light Red
            fg="#721c24",
            font=("Arial", 10, "bold"),
            width=10,
            cursor="hand2"
        )
        self.btn_cash_out.pack(side="left", padx=2)

        # --- table frame ---
        table_frame = tk.Frame(self.container)
        table_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # scrollbar
        tree_scroll = ttk.Scrollbar(table_frame)
        tree_scroll.pack(side="right", fill="y")

        # treeview (table)
        self.tree = ttk.Treeview(
            table_frame,
            columns=("No", "Date", "Description", "Amount", "Type"),
            show="headings",
            yscrollcommand=tree_scroll.set,
        )
        tree_scroll.config(command=self.tree.yview)

        self.tree.heading("No", text="No.")
        self.tree.heading("Date", text="Date")
        self.tree.heading("Description", text="Description")
        self.tree.heading("Amount", text="Amount (₹)")
        self.tree.heading("Type", text="Type")

        self.tree.column("No", width=50, anchor="center")
        self.tree.column("Date", width=100, anchor="center")
        self.tree.column("Description", width=240, anchor="w")
        self.tree.column("Amount", width=100, anchor="e")
        self.tree.column("Type", width=100, anchor="center")

        self.tree.pack(fill="both", expand=True)

        # database ID store mapping
        self.row_id_map = {}

        # delete button
        btn_delete = tk.Button(
            self.container,
            text="Delete Selected",
            command=self.delete_transaction,
            bg="#f44336",
            fg="white",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=5,
            cursor="hand2",
        )
        btn_delete.pack(pady=5)

        # load data
        self.load_data()

    def go_back_to_main(self):
        if self.on_back:
            self.on_back()
        elif hasattr(self.root, "destroy"):
            self.root.destroy()

    def add_transaction(self, t_type):
        date = self.ent_date.get()
        desc = self.ent_desc.get()
        amount = self.ent_amount.get()

        if not date or not desc or not amount:
            messagebox.showerror("Error", "All fields are required!")
            return

        try:
            amount = float(amount)
        except ValueError:
            messagebox.showerror("Error", "Amount must be a valid number!")
            return

        conn = connect()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO transactions (date, description, amount, type, user_id) VALUES (?, ?, ?, ?, ?)",
            (date, desc, amount, t_type, self.user["id"]),
        )
        conn.commit()
        conn.close()

        messagebox.showinfo("Success", f"{t_type} transaction added successfully!")
        self.clear_entries()
        self.load_data()

    def load_data(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        self.row_id_map.clear()

        conn = connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, date, description, amount, type FROM transactions WHERE user_id = ? ORDER BY id DESC", 
            (self.user["id"],)
        )
        rows = cursor.fetchall()

        total_in = 0
        total_out = 0

        total_rows = len(rows)
        for idx, row in enumerate(rows, start=1):
            db_id = row[0]
            serial_no = f"No. {total_rows - idx + 1}"
            
            display_values = (serial_no, row[1], row[2], row[3], row[4])
            item_id = self.tree.insert("", "end", values=display_values)
            
            self.row_id_map[item_id] = db_id

            # Arithmetic calculation logic: Cash In ઉમેરાશે અને Cash Out બાદ થશે (Net Balance માં અસર કરશે)
            if row[4] == "Cash In":
                total_in += row[3]
            else:
                total_out += row[3]

        conn.close()

        net_balance = total_in - total_out
        self.lbl_total_in.config(text=f"Total In: ₹{total_in:,.2f}")
        self.lbl_total_out.config(text=f"Total Out: ₹{total_out:,.2f}")
        self.lbl_balance.config(text=f"Net Balance: ₹{net_balance:,.2f}")

    def delete_transaction(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning(
                "Warning", "Please select a transaction to delete!"
            )
            return

        item_id = selected_item[0]
        trans_id = self.row_id_map.get(item_id)

        if not trans_id:
            messagebox.showerror("Error", "Could not find transaction ID!")
            return

        confirm = messagebox.askyesno(
            "Confirm", "Are you sure you want to delete this transaction?"
        )
        if confirm:
            conn = connect()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM transactions WHERE id=? AND user_id=?", (trans_id, self.user["id"]))
            conn.commit()
            conn.close()

            messagebox.showinfo("Success", "Transaction deleted successfully!")
            self.load_data()

    def clear_entries(self):
        self.ent_desc.delete(0, tk.END)
        self.ent_amount.delete(0, tk.END)


if __name__ == "__main__":
    root = tk.Tk()
    app = DATA(root)
    root.mainloop()
