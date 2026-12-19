import csv
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

# PDF અને Excel માટે જરૂરી મોડ્યુલ્સ ચેક કરવા
try:
    import pandas as pd
except ImportError:
    pd = None

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
except ImportError:
    canvas = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "cashbook.db")
ADMIN_SESSION_PATH = os.path.join(BASE_DIR, "admin_session.json")
BLUE, DARK, BG, CARD = "#4A6CF7", "#0B1426", "#F5F7FA", "#FFFFFF"


def setup_admin_database():
    """Create tables and ensure the admin password is always 'admin'."""
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS admin_users (id INTEGER PRIMARY KEY,"
            " username TEXT UNIQUE, password TEXT, role TEXT, active INTEGER DEFAULT"
            " 1)"
        )
        con.execute(
            "INSERT OR IGNORE INTO admin_users (id,username,password,role) VALUES"
            " (1,'admin','admin','Administrator')"
        )
        con.execute(
            "UPDATE admin_users SET password = 'admin' WHERE username = 'admin'"
        )


def current_admin():
    """Return the active admin session only if its account is still enabled."""
    try:
        with open(ADMIN_SESSION_PATH, encoding="utf-8") as file:
            session = json.load(file)
        admin_id = session.get("id")
        if not isinstance(admin_id, int):
            return None
        with sqlite3.connect(DB_PATH) as con:
            row = con.execute(
                "SELECT id, username, role FROM admin_users WHERE id = ? AND active ="
                " 1",
                (admin_id,),
            ).fetchone()
        return (
            {"id": row[0], "username": row[1], "role": row[2]} if row else None
        )
    except (FileNotFoundError, json.JSONDecodeError, AttributeError):
        return None


def clear_admin_session():
    if os.path.exists(ADMIN_SESSION_PATH):
        os.remove(ADMIN_SESSION_PATH)


def show_admin_login():
    setup_admin_database()
    root = tk.Tk()
    root.title("Admin Login - DATA CREST")
    root.geometry("430x365")
    root.configure(bg=DARK)
    root.resizable(False, False)

    card = tk.Frame(root, bg="#111D32", padx=38, pady=32)
    card.place(relx=0.5, rely=0.5, anchor="center", width=360, height=300)
    tk.Label(
        card,
        text="DATA CREST",
        font=("Arial", 20, "bold"),
        bg="#111D32",
        fg="white",
    ).pack()
    tk.Label(
        card,
        text="Administrator sign in",
        font=("Arial", 10),
        bg="#111D32",
        fg="#AAB4C5",
    ).pack(pady=(4, 23))
    tk.Label(
        card,
        text="Username",
        font=("Arial", 10, "bold"),
        bg="#111D32",
        fg="white",
    ).pack(anchor="w")
    username = tk.Entry(
        card,
        font=("Arial", 11),
        bg="#1C2E4A",
        fg="white",
        insertbackground="white",
        bd=0,
    )
    username.pack(fill="x", ipady=7, pady=(5, 14))
    tk.Label(
        card,
        text="Password",
        font=("Arial", 10, "bold"),
        bg="#111D32",
        fg="white",
    ).pack(anchor="w")
    password = tk.Entry(
        card,
        font=("Arial", 11),
        bg="#1C2E4A",
        fg="white",
        insertbackground="white",
        bd=0,
        show="*",
    )
    password.pack(fill="x", ipady=7, pady=(5, 20))

    def sign_in():
        with sqlite3.connect(DB_PATH) as con:
            row = con.execute(
                "SELECT id, username, role, password FROM admin_users WHERE username ="
                " ? AND active = 1",
                (username.get().strip(),),
            ).fetchone()
        if not row or not secrets.compare_digest(password.get(), row[3]):
            messagebox.showerror(
                "Access denied",
                "Incorrect admin username or password.",
                parent=root,
            )
            password.delete(0, "end")
            return
        with open(ADMIN_SESSION_PATH, "w", encoding="utf-8") as file:
            json.dump({"id": row[0], "username": row[1]}, file)
        root.destroy()
        launch_admin_panel()

    tk.Button(
        card,
        text="Login",
        command=sign_in,
        bg=BLUE,
        fg="white",
        font=("Arial", 11, "bold"),
        bd=0,
        pady=8,
    ).pack(fill="x")
    password.bind("<Return>", lambda event: sign_in())
    username.focus_set()
    root.mainloop()


def launch_admin_panel():
    root = tk.Tk()
    AdminPanel(root)
    root.mainloop()


class AdminPanel:

    def __init__(self, root):
        self.root = root
        root.title("DATA CREST - Admin Panel")
        root.geometry("1100x700")
        root.minsize(900, 600)
        root.configure(bg=BG)
        self.setup_db()

        header = tk.Frame(root, bg=DARK, pady=15, padx=24)
        header.pack(fill="x")
        tk.Label(
            header,
            text="DATA CREST  |  Admin Panel",
            bg=DARK,
            fg="white",
            font=("Arial", 18, "bold"),
        ).pack(side="left")

        logout_link = tk.Label(
            header,
            text="Logout",
            bg=DARK,
            fg="#FF4D4D",
            font=("Arial", 11, "underline", "bold"),
            cursor="hand2",
        )
        logout_link.pack(side="right", padx=15)
        logout_link.bind("<Button-1>", lambda e: self.logout())

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg=DARK, width=190)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        self.tabs = ttk.Notebook(body)
        self.tabs.pack(side="right", fill="both", expand=True, padx=20, pady=18)

        self.overview_tab = tk.Frame(self.tabs, bg=BG)
        self.transactions_tab = tk.Frame(self.tabs, bg=BG)
        self.users_tab = tk.Frame(self.tabs, bg=BG)
        self.categories_tab = tk.Frame(self.tabs, bg=BG)
        self.reports_tab = tk.Frame(self.tabs, bg=BG)
        self.backup_tab = tk.Frame(self.tabs, bg=BG)
        self.activity_tab = tk.Frame(self.tabs, bg=BG)

        for name, tab in [
            ("Overview", self.overview_tab),
            ("Transactions", self.transactions_tab),
            ("User Records", self.users_tab),
            ("Categories", self.categories_tab),
            ("Reports", self.reports_tab),
            ("Backup", self.backup_tab),
            ("Activity Log", self.activity_tab),
        ]:
            self.tabs.add(tab, text=f"  {name}  ")

        tk.Label(
            sidebar,
            text="ADMIN MENU",
            bg=DARK,
            fg="#9CA3AF",
            font=("Arial", 9, "bold"),
        ).pack(anchor="w", padx=20, pady=(25, 8))

        for name, tab in [
            ("Overview", self.overview_tab),
            ("Transactions", self.transactions_tab),
            ("User Records", self.users_tab),
            ("Categories", self.categories_tab),
            ("Reports", self.reports_tab),
            ("Backup", self.backup_tab),
            ("Activity Log", self.activity_tab),
        ]:
            tk.Button(
                sidebar,
                text=name,
                command=lambda page=tab: self.tabs.select(page),
                bg=DARK,
                fg="white",
                activebackground=BLUE,
                activeforeground="white",
                anchor="w",
                bd=0,
                padx=20,
                pady=11,
                font=("Arial", 10),
            ).pack(fill="x", padx=8, pady=2)

        self.build_overview()
        self.build_transactions()
        self.build_users()
        self.build_categories()
        self.build_reports()
        self.build_backup()
        self.build_activity()
        self.refresh_all()

    def db(self):
        return sqlite3.connect(DB_PATH)

    def setup_db(self):
        setup_admin_database()
        with self.db() as con:
            con.execute(
                "CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY"
                " AUTOINCREMENT, date TEXT, description TEXT, amount REAL, type TEXT)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS admin_users (id INTEGER PRIMARY KEY,"
                " username TEXT UNIQUE, password TEXT, role TEXT, active INTEGER DEFAULT"
                " 1)"
            )
            con.execute("""CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                        email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                        password_hash TEXT NOT NULL,
                        created_at TEXT NOT NULL)""")
            con.execute(
                "CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY, name"
                " TEXT UNIQUE, kind TEXT)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS activity_log (id INTEGER PRIMARY KEY,"
                " action TEXT, created_at TEXT)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value"
                " TEXT)"
            )
            con.execute("""CREATE TABLE IF NOT EXISTS clients (id INTEGER PRIMARY KEY AUTOINCREMENT,
                        first_name TEXT, last_name TEXT, username TEXT, country TEXT, phone TEXT)""")
            con.execute(
                "INSERT OR IGNORE INTO admin_users (id,username,password,role) VALUES"
                " (1,'admin','admin','Administrator')"
            )
            con.execute(
                "UPDATE admin_users SET password = 'admin' WHERE username = 'admin'"
            )
            for n, k in [
                ("Sales", "Cash In"),
                ("Purchase", "Cash Out"),
                ("Other", "Cash Out"),
            ]:
                con.execute(
                    "INSERT OR IGNORE INTO categories (name,kind) VALUES (?,?)", (n, k)
                )

    def log(self, action):
        with self.db() as con:
            con.execute(
                "INSERT INTO activity_log (action,created_at) VALUES (?,?)",
                (action, datetime.now().strftime("%d-%m-%Y %H:%M")),
            )

    def tree(self, parent, cols, widths=None):
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="both", expand=True, padx=18, pady=12)
        t = ttk.Treeview(frame, columns=cols, show="headings")
        for i, c in enumerate(cols):
            t.heading(c, text=c)
            t.column(c, width=(widths or [130] * len(cols))[i], anchor="center")
        y = ttk.Scrollbar(frame, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=y.set)
        t.pack(side="left", fill="both", expand=True)
        y.pack(side="right", fill="y")
        return t

    def build_overview(self):
        self.summary = tk.Frame(self.overview_tab, bg=BG)
        self.summary.pack(fill="x", padx=18, pady=20)
        tk.Label(
            self.overview_tab,
            text="Live business summary",
            bg=BG,
            fg=DARK,
            font=("Arial", 16, "bold"),
        ).pack(anchor="w", padx=20)
        self.recent = self.tree(
            self.overview_tab,
            ("Date", "Description", "Amount", "Type"),
            [140, 380, 150, 150],
        )

    def build_transactions(self):
        bar = tk.Frame(self.transactions_tab, bg=BG)
        bar.pack(fill="x", padx=18, pady=(14, 0))
        tk.Button(
            bar,
            text="Refresh",
            command=self.refresh_transactions,
            bg=BLUE,
            fg="white",
            bd=0,
            padx=12,
        ).pack(side="left")
        tk.Button(
            bar,
            text="Delete selected",
            command=self.delete_transaction,
            bg="#DC3545",
            fg="white",
            bd=0,
            padx=12,
        ).pack(side="right")
        self.trans_tree = self.tree(
            self.transactions_tab,
            ("ID", "Date", "Description", "Amount", "Type"),
            [70, 140, 380, 140, 140],
        )

    def build_users(self):
        bar = tk.Frame(self.users_tab, bg=BG)
        bar.pack(fill="x", padx=18, pady=(18, 0))
        tk.Label(
            bar,
            text="All User Records",
            bg=BG,
            fg=DARK,
            font=("Arial", 16, "bold"),
        ).pack(side="left")
        tk.Button(
            bar,
            text="Refresh",
            command=self.refresh_users,
            bg=BLUE,
            fg="white",
            bd=0,
            padx=12,
        ).pack(side="right")
        tk.Label(
            self.users_tab,
            text="Every account created from the Login window is listed here.",
            bg=BG,
            fg="#6C757D",
        ).pack(anchor="w", padx=18, pady=(4, 0))
        self.user_tree = self.tree(
            self.users_tab,
            ("User ID", "Username", "Gmail", "Created At"),
            [90, 220, 280, 220],
        )

    def build_categories(self):
        form = tk.Frame(self.categories_tab, bg=BG)
        form.pack(fill="x", padx=18, pady=14)
        self.cat_name = tk.Entry(form, width=25)
        self.cat_kind = ttk.Combobox(
            form, values=["Cash In", "Cash Out"], state="readonly", width=15
        )
        self.cat_kind.set("Cash Out")
        tk.Label(form, text="Category", bg=BG).pack(side="left")
        self.cat_name.pack(side="left", padx=8)
        self.cat_kind.pack(side="left", padx=8)
        tk.Button(
            form,
            text="Add",
            command=self.add_category,
            bg=BLUE,
            fg="white",
            bd=0,
            padx=12,
        ).pack(side="left")
        tk.Button(
            form,
            text="Delete selected",
            command=self.delete_category,
            bg="#DC3545",
            fg="white",
            bd=0,
            padx=12,
        ).pack(side="right")
        self.cat_tree = self.tree(
            self.categories_tab, ("ID", "Category", "Type"), [100, 400, 250]
        )

    def build_reports(self):
        tk.Label(
            self.reports_tab,
            text="Export all database records (Users & Transactions) to PDF or Excel.",
            bg=BG,
            fg=DARK,
            font=("Arial", 14, "bold"),
        ).pack(pady=(50, 15))

        btn_frame = tk.Frame(self.reports_tab, bg=BG)
        btn_frame.pack()

        tk.Button(
            btn_frame,
            text="Export PDF Report",
            command=self.export_pdf_report,
            bg="#DC3545",
            fg="white",
            bd=0,
            padx=20,
            pady=10,
            font=("Arial", 11, "bold"),
        ).pack(side="left", padx=10)

        tk.Button(
            btn_frame,
            text="Export Excel (XLSX) Report",
            command=self.export_excel_report,
            bg="#198754",
            fg="white",
            bd=0,
            padx=20,
            pady=10,
            font=("Arial", 11, "bold"),
        ).pack(side="left", padx=10)

    def build_backup(self):
        tk.Label(
            self.backup_tab,
            text="Database backup & restore",
            bg=BG,
            fg=DARK,
            font=("Arial", 14, "bold"),
        ).pack(pady=(50, 10))
        tk.Button(
            self.backup_tab,
            text="Create Backup",
            command=self.backup,
            bg="#198754",
            fg="white",
            bd=0,
            padx=20,
            pady=10,
        ).pack(pady=8)
        tk.Button(
            self.backup_tab,
            text="Restore Backup",
            command=self.restore,
            bg="#DC3545",
            fg="white",
            bd=0,
            padx=20,
            pady=10,
        ).pack(pady=8)

    def build_activity(self):
        self.log_tree = self.tree(self.activity_tab, ("When", "Action"), [240, 600])

    def logout(self):
        if not messagebox.askyesno(
            "Admin logout", "Log out of the admin panel?", parent=self.root
        ):
            return
        clear_admin_session()
        self.root.destroy()
        show_admin_login()

    def refresh_all(self):
        self.refresh_overview()
        self.refresh_transactions()
        self.refresh_users()
        self.refresh_categories()
        self.refresh_activity()

    def fill(self, tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=row)

    def refresh_overview(self):
        with self.db() as c:
            rows = c.execute(
                "SELECT date,description,amount,type FROM transactions ORDER BY id DESC"
                " LIMIT 10"
            ).fetchall()
            totals = c.execute(
                "SELECT COALESCE(SUM(CASE WHEN lower(type) LIKE '%in%' THEN amount ELSE"
                " -amount END),0), COALESCE(SUM(CASE WHEN lower(type) LIKE '%in%'"
                " THEN amount END),0), COALESCE(SUM(CASE WHEN lower(type) LIKE '%out%'"
                " THEN amount END),0) FROM transactions"
            ).fetchone()
            user_count = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        for w in self.summary.winfo_children():
            w.destroy()
        for label, value, color in [
            ("TOTAL USERS", user_count, "#7C3AED"),
            ("NET BALANCE", totals[0], BLUE),
            ("CASH IN", totals[1], "#198754"),
            ("CASH OUT", totals[2], "#DC3545"),
        ]:
            f = tk.Frame(self.summary, bg=CARD, padx=22, pady=18)
            f.pack(side="left", fill="x", expand=True, padx=8)
            tk.Label(f, text=label, bg=CARD, fg="#6C757D").pack(anchor="w")
            display = (
                str(value) if label == "TOTAL USERS" else f"₹{value:,.2f}"
            )
            tk.Label(
                f, text=display, bg=CARD, fg=color, font=("Arial", 20, "bold")
            ).pack(anchor="w")
        self.fill(self.recent, rows)

    def refresh_transactions(self):
        with self.db() as c:
            self.fill(
                self.trans_tree,
                c.execute(
                    "SELECT id,date,description,amount,type FROM transactions ORDER BY"
                    " id DESC"
                ).fetchall(),
            )

    def refresh_users(self):
        with self.db() as c:
            self.fill(
                self.user_tree,
                c.execute(
                    "SELECT id,username,email,created_at FROM users ORDER BY id DESC"
                ).fetchall(),
            )

    def refresh_categories(self):
        with self.db() as c:
            self.fill(
                self.cat_tree,
                c.execute(
                    "SELECT id,name,kind FROM categories ORDER BY name"
                ).fetchall(),
            )

    def refresh_activity(self):
        with self.db() as c:
            self.fill(
                self.log_tree,
                c.execute(
                    "SELECT created_at,action FROM activity_log ORDER BY id DESC LIMIT"
                    " 100"
                ).fetchall(),
            )

    def selected(self, tree):
        s = tree.selection()
        return tree.item(s[0])["values"] if s else None

    def delete_transaction(self):
        row = self.selected(self.trans_tree)
        if not row:
            return messagebox.showwarning(
                "Select transaction", "Select a transaction first."
            )
        if messagebox.askyesno("Confirm", "Delete selected transaction?"):
            with self.db() as c:
                c.execute("DELETE FROM transactions WHERE id=?", (row[0],))
            self.log(f"Deleted transaction #{row[0]}")
            self.refresh_transactions()
            self.refresh_overview()
            self.refresh_activity()

    def add_category(self):
        if not self.cat_name.get().strip():
            return messagebox.showwarning("Missing category", "Enter a category name.")
        try:
            with self.db() as c:
                c.execute(
                    "INSERT INTO categories (name,kind) VALUES (?,?)",
                    (self.cat_name.get().strip(), self.cat_kind.get()),
                )
            self.log(f"Added category {self.cat_name.get().strip()}")
            self.cat_name.delete(0, "end")
            self.refresh_categories()
            self.refresh_activity()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "This category already exists.")

    def delete_category(self):
        row = self.selected(self.cat_tree)
        if not row:
            return messagebox.showwarning("Select category", "Select a category first.")
        with self.db() as c:
            c.execute("DELETE FROM categories WHERE id=?", (row[0],))
        self.log(f"Deleted category {row[1]}")
        self.refresh_categories()
        self.refresh_activity()

    def export_excel_report(self):
        if pd is None:
            messagebox.showerror(
                "Library Missing",
                "Pandas/Openpyxl library is not installed. Please run: pip install pandas openpyxl",
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="data_crest_full_report.xlsx",
        )
        if not path:
            return

        try:
            with self.db() as con:
                users_df = pd.read_sql_query(
                    "SELECT id AS User_ID, username AS Username, email AS Email, created_at AS Created_At FROM users",
                    con,
                )
                trans_df = pd.read_sql_query(
                    "SELECT id AS Trans_ID, date AS Date, description AS Description, amount AS Amount, type AS Type FROM transactions",
                    con,
                )

            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                users_df.to_excel(writer, sheet_name="All Users", index=False)
                trans_df.to_excel(writer, sheet_name="Transactions", index=False)

            self.log("Exported Excel report with all users")
            self.refresh_activity()
            messagebox.showinfo("Saved", "Excel report exported successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export Excel: {e}")

    def export_pdf_report(self):
        if canvas is None:
            messagebox.showerror(
                "Library Missing",
                "ReportLab library is not installed. Please run: pip install reportlab",
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile="data_crest_full_report.pdf",
        )
        if not path:
            return

        try:
            with self.db() as con:
                users = con.execute(
                    "SELECT id, username, email, created_at FROM users"
                ).fetchall()
                transactions = con.execute(
                    "SELECT id, date, description, amount, type FROM transactions"
                ).fetchall()

            pdf = canvas.Canvas(path, pagesize=letter)
            width, height = letter

            # Title
            pdf.setFont("Helvetica-Bold", 16)
            pdf.drawString(50, height - 40, "DATA CREST - Complete Database Report")
            pdf.setFont("Helvetica", 10)
            pdf.drawString(
                50,
                height - 55,
                f"Generated on: {datetime.now().strftime('%d-%m-%Y %H:%M')}",
            )

            y = height - 90

            # Users Section
            pdf.setFont("Helvetica-Bold", 12)
            pdf.drawString(50, y, "All Registered Users:")
            y -= 20

            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(50, y, "ID")
            pdf.drawString(90, y, "Username")
            pdf.drawString(220, y, "Email")
            pdf.drawString(400, y, "Created At")
            y -= 15
            pdf.setFont("Helvetica", 9)

            for u in users:
                if y < 50:
                    pdf.showPage()
                    y = height - 50
                pdf.drawString(50, y, str(u[0]))
                pdf.drawString(90, y, str(u[1]))
                pdf.drawString(220, y, str(u[2]))
                pdf.drawString(400, y, str(u[3]))
                y -= 15

            y -= 20
            if y < 100:
                pdf.showPage()
                y = height - 50

            # Transactions Section
            pdf.setFont("Helvetica-Bold", 12)
            pdf.drawString(50, y, "All Transactions:")
            y -= 20

            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(50, y, "ID")
            pdf.drawString(90, y, "Date")
            pdf.drawString(180, y, "Description")
            pdf.drawString(380, y, "Amount")
            pdf.drawString(460, y, "Type")
            y -= 15
            pdf.setFont("Helvetica", 9)

            for t in transactions:
                if y < 50:
                    pdf.showPage()
                    y = height - 50
                pdf.drawString(50, y, str(t[0]))
                pdf.drawString(90, y, str(t[1]))
                pdf.drawString(180, y, str(t[2][:30]))
                pdf.drawString(380, y, str(t[3]))
                pdf.drawString(460, y, str(t[4]))
                y -= 15

            pdf.save()
            self.log("Exported PDF report with all users")
            self.refresh_activity()
            messagebox.showinfo("Saved", "PDF report exported successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export PDF: {e}")

    def backup(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("Database files", "*.db")],
            initialfile=f"cashbook_backup_{datetime.now():%Y%m%d}.db",
        )
        if path:
            shutil.copy2(DB_PATH, path)
            self.log("Created database backup")
            self.refresh_activity()
            messagebox.showinfo("Backup", "Backup created successfully.")

    def restore(self):
        path = filedialog.askopenfilename(filetypes=[("Database files", "*.db")])
        if path and messagebox.askyesno(
            "Confirm restore", "This replaces current data. Continue?"
        ):
            shutil.copy2(path, DB_PATH)
            self.setup_db()
            self.log("Restored database backup")
            self.refresh_all()
            messagebox.showinfo("Restore", "Backup restored successfully.")


if __name__ == "__main__":
    setup_admin_database()
    clear_admin_session()
    show_admin_login()
