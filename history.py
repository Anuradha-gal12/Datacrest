from datetime import datetime
import os
import sqlite3
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from auth import connect, current_user, init_database

# Excel ane PDF mate try import
try:
    import pandas as pd
except ImportError:
    pd = None

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.lib import colors
    reportlab_available = True
except ImportError:
    reportlab_available = False


class HistoryApp:

    def __init__(self, root, on_back=None):
        self.root = root
        self.on_back = on_back

        if hasattr(root, "title") and callable(getattr(root, "title")):
            try:
                self.root.title("Transaction History - DATA CREST")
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
        self.user = current_user()

        self.container = tk.Frame(root, bg="#f4f6f9")
        self.container.pack(fill="both", expand=True)

        # --- Top Navigation Bar (Uperni Side) ---
        top_bar = tk.Frame(self.container, bg="#0B1426", height=60)
        top_bar.pack(side="top", fill="x")
        top_bar.pack_propagate(False)

        # Left side of Top Bar: Back & Filters
        left_nav = tk.Frame(top_bar, bg="#0B1426")
        left_nav.pack(side="left", padx=10, pady=10)

        def nav_btn(parent, text, command, fg_color="white"):
            btn = tk.Button(
                parent,
                text=text,
                bg="#0B1426",
                fg=fg_color,
                font=("Arial", 9, "bold"),
                bd=0,
                padx=8,
                pady=6,
                activebackground="#4A6CF7",
                activeforeground="white",
                command=command,
                cursor="hand2",
            )
            btn.pack(side="left", padx=4)
            return btn

        nav_btn(left_nav, "← Back", self.go_back)
        nav_btn(left_nav, "All History", self.load_all)
        nav_btn(left_nav, "Monthly History", self.load_monthly)
        nav_btn(left_nav, "Weekly History", self.load_weekly)

        # Right side of Top Bar: Exports & Exit
        right_nav = tk.Frame(top_bar, bg="#0B1426")
        right_nav.pack(side="right", padx=10, pady=10)

        btn_excel = tk.Button(
            right_nav,
            text="📊 Excel",
            command=self.export_excel,
            bg="white",
            fg="#198754",
            font=("Arial", 9, "bold"),
            bd=0,
            padx=8,
            pady=5,
            cursor="hand2",
        )
        btn_excel.pack(side="left", padx=4)

        btn_pdf = tk.Button(
            right_nav,
            text="📄 PDF",
            command=self.export_pdf,
            bg="white",
            fg="#dc3545",
            font=("Arial", 9, "bold"),
            bd=0,
            padx=8,
            pady=5,
            cursor="hand2",
        )
        btn_pdf.pack(side="left", padx=4)

        btn_exit = tk.Button(
            right_nav,
            text="❌ Exit",
            bg="#0B1426",
            fg="#DC3545",
            font=("Arial", 9, "bold"),
            bd=0,
            padx=8,
            pady=6,
            activebackground="#DC3545",
            activeforeground="white",
            command=self.exit_app,
            cursor="hand2",
        )
        btn_exit.pack(side="left", padx=4)

        # --- Main Content Area ---
        main_content = tk.Frame(self.container, bg="#f4f6f9")
        main_content.pack(side="top", fill="both", expand=True, padx=20, pady=15)

        # --- Header Frame (Title) ---
        header_frame = tk.Frame(main_content, bg="#f4f6f9")
        header_frame.pack(fill="x", pady=(0, 15))

        title_label = tk.Label(
            header_frame,
            text="Transaction History & Reports",
            font=("Arial", 18, "bold"),
            bg="#f4f6f9",
            fg="#0B1426",
        )
        title_label.pack(side="left")

        # --- Table Frame ---
        table_frame = tk.Frame(main_content)
        table_frame.pack(fill="both", expand=True)

        tree_scroll = ttk.Scrollbar(table_frame)
        tree_scroll.pack(side="right", fill="y")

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
        self.tree.column("Date", width=110, anchor="center")
        self.tree.column("Description", width=230, anchor="w")
        self.tree.column("Amount", width=100, anchor="e")
        self.tree.column("Type", width=90, anchor="center")

        self.tree.pack(fill="both", expand=True)

        self.load_all()

    # --- Navigation Functions ---
    def go_back(self):
        if self.on_back:
            self.on_back()
        elif hasattr(self.root, "destroy"):
            self.root.destroy()

    def exit_app(self):
        if self.on_back:
            self.on_back()
        else:
            if hasattr(self.root, "destroy"):
                self.root.destroy()
            sys.exit()

    # --- Database & Logic ---
    def fetch_data(self):
        try:
            conn = connect()
            cursor = conn.cursor()
            if not self.user:
                return []
            cursor.execute("SELECT id, date, description, amount, type FROM transactions WHERE user_id = ? ORDER BY id ASC", (self.user["id"],))
            rows = cursor.fetchall()
            conn.close()
            return rows
        except Exception as e:
            print("Database Error:", e)
            return []

    def display_rows(self, rows):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for idx, row in enumerate(rows, start=1):
            serial_no = f"No. {idx}"
            display_values = (serial_no, row[1], row[2], row[3], row[4])
            self.tree.insert("", "end", values=display_values)

    def load_all(self):
        rows = self.fetch_data()
        self.display_rows(rows)

    def load_monthly(self):
        rows = self.fetch_data()
        now = datetime.now()
        filtered = []
        for row in rows:
            try:
                d = datetime.strptime(row[1], "%d-%m-%Y")
                if d.month == now.month and d.year == now.year:
                    filtered.append(row)
            except:
                pass
        self.display_rows(filtered)

    def load_weekly(self):
        rows = self.fetch_data()
        now = datetime.now()
        filtered = []
        for row in rows:
            try:
                d = datetime.strptime(row[1], "%d-%m-%Y")
                diff = (now - d).days
                if 0 <= diff <= 7:
                    filtered.append(row)
            except:
                pass
        self.display_rows(filtered)

    # --- EXPORT TO EXCEL ---
    def export_excel(self):
        if pd is None:
            messagebox.showerror(
                "Error", "Pandas library is not installed! Run 'pip install pandas openpyxl'"
            )
            return

        rows = []
        for child in self.tree.get_children():
            rows.append(self.tree.item(child)["values"])

        if not rows:
            messagebox.showwarning("Warning", "No data available to export!")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx"), ("All Files", "*.*")],
            title="Save as Excel",
        )

        if file_path:
            try:
                df = pd.DataFrame(
                    rows, columns=["No.", "Date", "Description", "Amount (₹)", "Type"]
                )
                df.to_excel(file_path, index=False)
                messagebox.showinfo(
                    "Success", f"Data successfully exported to Excel!\n{file_path}"
                )
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export Excel: {e}")

    # --- EXPORT TO PDF ---
    def export_pdf(self):
        if not reportlab_available:
            messagebox.showerror(
                "Error", "ReportLab library is not installed! Run 'pip install reportlab'"
            )
            return

        rows = []
        for child in self.tree.get_children():
            rows.append(self.tree.item(child)["values"])

        if not rows:
            messagebox.showwarning("Warning", "No data available to export!")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf"), ("All Files", "*.*")],
            title="Save as PDF",
        )

        if file_path:
            try:
                doc = SimpleDocTemplate(file_path, pagesize=letter)
                element_list = []

                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                styles = getSampleStyleSheet()
                title_style = ParagraphStyle(
                    'TitleStyle',
                    parent=styles['Heading1'],
                    fontSize=18,
                    textColor=colors.HexColor('#0B1426'),
                    spaceAfter=15,
                )
                element_list.append(Paragraph("DATA CREST - Transaction History", title_style))
                element_list.append(Spacer(1, 10))

                title_data_list = [["No.", "Date", "Description", "Amount (₹)", "Type"]]
                for r in rows:
                    title_data_list.append([str(r[0]), str(r[1]), str(r[2]), str(r[3]), str(r[4])])

                t = Table(title_data_list, colWidths=[40, 90, 220, 90, 90])
                t.setStyle(
                    TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0B1426')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f9f9f9')),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ])
                )

                element_list.append(t)
                doc.build(element_list)

                messagebox.showinfo(
                    "Success", f"Data successfully exported to PDF!\n{file_path}"
                )
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export PDF: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = HistoryApp(root)
    root.mainloop()
