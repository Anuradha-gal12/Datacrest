import sqlite3
import tkinter as tk
from auth import connect, current_user, init_database

# --- Theme Colors ---
BG_COLOR = "#F5F7FA"
CARD_BG = "#FFFFFF"
ACCENT_BLUE = "#4A6CF7"
TEXT_DARK = "#0B1426"
TEXT_GRAY = "#6C757D"
GREEN_COLOR = "#28A745"
RED_COLOR = "#DC3545"

# --- Main Window ---
root = tk.Tk()
root.title("Recent Transactions - Data Crest")
root.geometry("600x600")
root.config(bg=BG_COLOR)
root.resizable(False, False)
init_database()
ACTIVE_USER = current_user()

# --- Header ---
header_frame = tk.Frame(root, bg=BG_COLOR)
header_frame.pack(fill="x", padx=20, pady=20)

tk.Label(header_frame, text="All Recent Transactions", font=("Arial", 16, "bold"), bg=BG_COLOR, fg=TEXT_DARK).pack(side="left")

# --- Main Container for List ---
container = tk.Frame(root, bg=CARD_BG, padx=15, pady=15, highlightbackground="#DCDCDC", highlightthickness=1)
container.pack(fill="both", expand=True, padx=20, pady=(0, 20))


def load_transactions():
    for widget in container.winfo_children():
        widget.destroy()

    tk.Label(container, text="Transactions List", bg=CARD_BG, fg=TEXT_DARK, font=("Arial", 11, "bold")).pack(anchor="w", pady=(0, 10))

    transactions_found = False

    try:
        if not ACTIVE_USER:
            return
        conn = connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        if tables:
            table_name = tables[0][0]
            for t in tables:
                t_lower = t[0].lower()
                if 'trans' in t_lower or 'entry' in t_lower or 'cash' in t_lower:
                    table_name = t[0]
                    break
            
            if table_name == "transactions":
                cursor.execute("SELECT id, date, description, amount, type FROM transactions WHERE user_id = ? ORDER BY rowid DESC", (ACTIVE_USER["id"],))
            else:
                cursor.execute(f"SELECT * FROM {table_name} ORDER BY rowid DESC")
            rows = cursor.fetchall()
            
            for row in rows:
                transactions_found = True
                title = str(row[0]) if len(row) > 0 else "Transaction"
                amount = 0.0
                t_type = "Cash In"
                time_str = "Recent"
                
                for item in row[1:]:
                    try:
                        val = float(item)
                        amount = val
                    except ValueError:
                        item_str = str(item)
                        if any(k in item_str.lower() for k in ["in", "credit", "cashin", "+"]):
                            t_type = "Cash In"
                        elif any(k in item_str.lower() for k in ["out", "debit", "cashout", "-"]):
                            t_type = "Cash Out"
                        elif ":" in item_str or "-" in item_str or len(item_str) > 5:
                            time_str = item_str

                if amount == 0.0 and len(row) > 1:
                    try:
                        amount = float(row[1])
                    except:
                        pass

                is_pos = "in" in t_type.lower() or "credit" in t_type.lower() or "+" in str(row)
                amt_str = f"+₹{abs(amount):,.2f}" if is_pos else f"-₹{abs(amount):,.2f}"
                icon = "💼" if is_pos else "🛒"
                amt_color = GREEN_COLOR if is_pos else RED_COLOR

                # Row UI Item
                item_frame = tk.Frame(container, bg=CARD_BG)
                item_frame.pack(fill="x", pady=6)

                left_sub = tk.Frame(item_frame, bg=CARD_BG)
                left_sub.pack(side="left")

                tk.Label(left_sub, text=icon, fg=TEXT_DARK, bg="#F0F2F5", font=("Arial", 11), width=3, height=1).pack(side="left", padx=(0, 10))

                text_sub = tk.Frame(left_sub, bg=CARD_BG)
                text_sub.pack(side="left")

                tk.Label(text_sub, text=title, fg=TEXT_DARK, bg=CARD_BG, font=("Arial", 9, "bold")).pack(anchor="w")
                tk.Label(text_sub, text=time_str, fg=TEXT_GRAY, bg=CARD_BG, font=("Arial", 8)).pack(anchor="w")

                tk.Label(item_frame, text=amt_str, fg=amt_color, bg=CARD_BG, font=("Arial", 10, "bold")).pack(side="right")

        conn.close()
    except Exception as e:
        print("Error:", e)

    if not transactions_found:
        tk.Label(container, text="No transactions found yet.", bg=CARD_BG, fg=TEXT_GRAY, font=("Arial", 9)).pack(pady=20)

    # Auto refresh every 2 seconds
    root.after(2000, load_transactions)


# Initial load
load_transactions()

root.mainloop()
