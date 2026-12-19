import importlib.util
import os
import sqlite3
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from auth import current_user, init_database, logout_user

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
init_database()
ACTIVE_USER = current_user()

if not ACTIVE_USER:
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")])
    sys.exit()

# Dynamically import DATA from "Add Data entry.py"
spec = importlib.util.spec_from_file_location("add_data_entry", os.path.join(BASE_DIR, "Add Data entry.py"))
add_data_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(add_data_module)
DATAClass = add_data_module.DATA

from history import HistoryApp
from account import AdminProfileApp


def format_currency(amount):
    try:
        val = float(amount)
    except (ValueError, TypeError):
        val = 0.0
        
    is_negative = val < 0
    amount_str = f"{abs(val):.2f}"
    parts = amount_str.split(".")
    integer_part = parts[0]
    decimal_part = parts[1]

    if len(integer_part) > 3:
        last_three = integer_part[-3:]
        remaining = integer_part[:-3]
        groups = []
        while len(remaining) > 0:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        formatted_int = ",".join(groups) + "," + last_three
    else:
        formatted_int = integer_part

    result = f"₹{formatted_int}.{decimal_part}"
    return f"-{result}" if is_negative else result


BG_COLOR = "#F5F7FA"
SIDEBAR_BG = "#FFFFFF"
CARD_BG = "#FFFFFF"
ACCENT_BLUE = "#4A6CF7"
TEXT_DARK = "#0B1426"
TEXT_GRAY = "#6C757D"
GREEN_COLOR = "#28A745"
RED_COLOR = "#DC3545"
CASH_IN_BG = "#E8F5E9"
CASH_OUT_BG = "#FDEDEC"

root = tk.Tk()
root.title("DATA CREST - Dashboard")
root.config(bg=BG_COLOR)

try:
    root.state('zoomed')
except Exception:
    root.attributes('-zoomed', True)

refresh_timer_id = None
last_fetched_data = None  # Cache to prevent unnecessary redraws
current_active_view = "Dashboard"
menu_buttons = {}


def get_dashboard_data():
    total_balance = 0.0
    cash_in = 0.0
    cash_out = 0.0
    transactions_list = []

    try:
        db_path = os.path.join(BASE_DIR, "cashbook.db")
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, date, description, amount, type FROM transactions WHERE user_id = ? ORDER BY id ASC",
                (ACTIVE_USER["id"],),
            )
            rows = cursor.fetchall()
            
            for idx, row in enumerate(rows, start=1):
                try:
                    serial_no = f"No. {idx}"
                    date_str = str(row[1])
                    title = str(row[2])
                    amount = float(row[3]) if row[3] is not None else 0.0
                    t_type = str(row[4])

                    is_pos = "in" in t_type.lower()
                    amt_str = f"+{format_currency(abs(amount))}" if is_pos else f"-{format_currency(abs(amount))}"
                    
                    if is_pos:
                        cash_in += abs(amount)
                        total_balance += abs(amount)
                    else:
                        cash_out += abs(amount)
                        total_balance -= abs(amount)
                        
                    transactions_list.append((serial_no, title, date_str, amt_str, is_pos))
                except Exception as ex:
                    print("Row mapping error:", ex)
    except Exception as e:
        print("DB Connection Error:", e)

    return total_balance, cash_in, cash_out, transactions_list


# --- Sidebar UI ---
sidebar = tk.Frame(root, bg=SIDEBAR_BG, width=220, highlightbackground="#E0E0E0", highlightthickness=1)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

logo_frame = tk.Frame(sidebar, bg=SIDEBAR_BG)
logo_frame.pack(pady=25, padx=20, anchor="w")
tk.Label(logo_frame, text="▲ DATA CREST", bg=SIDEBAR_BG, fg=ACCENT_BLUE, font=("Arial", 14, "bold")).pack(anchor="w")

tk.Label(sidebar, text="MAIN MENU", bg=SIDEBAR_BG, fg=TEXT_GRAY, font=("Arial", 9, "bold"), anchor="w").pack(pady=(10, 5), padx=20, fill="x")

def create_menu_btn(icon, text, view_name, fg_color=TEXT_DARK):
    btn = tk.Button(
        sidebar,
        text=f"    {icon}    {text}",
        bg=SIDEBAR_BG,
        fg=fg_color,
        font=("Arial", 10, "normal"),
        anchor="w",
        bd=0,
        padx=15,
        pady=10,
        command=lambda: switch_view(view_name),
        cursor="hand2",
        activebackground=ACCENT_BLUE,
        activeforeground="#FFFFFF",
    )
    btn.pack(fill="x", padx=10, pady=4)
    menu_buttons[view_name] = btn
    return btn

create_menu_btn("🏠", "Dashboard", "Dashboard")
create_menu_btn("📋", "Transactions", "Transactions")
create_menu_btn("📊", "History", "History")
create_menu_btn("💼", "Account", "Account")

tk.Frame(sidebar, bg="#E0E0E0", height=1).pack(fill="x", padx=20, pady=15)


def exit_app(event=None):
    global refresh_timer_id
    if refresh_timer_id:
        try:
            root.after_cancel(refresh_timer_id)
        except Exception:
            pass
    root.destroy()
    sys.exit()


def logout(event=None):
    if not messagebox.askyesno("Logout", "Do you want to logout?"):
        return
    global refresh_timer_id
    if refresh_timer_id:
        try:
            root.after_cancel(refresh_timer_id)
        except Exception:
            pass
    logout_user()
    root.destroy()
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "login.py")])


btn_logout = tk.Button(sidebar, text="    ↪    Logout", bg=SIDEBAR_BG, fg=RED_COLOR, font=("Arial", 10, "normal"), anchor="w", bd=0, padx=15, pady=10, command=logout, cursor="hand2", activebackground=RED_COLOR, activeforeground="#FFFFFF")
btn_logout.pack(fill="x", padx=10, pady=4)

btn_exit = tk.Button(sidebar, text="    ❌    Exit", bg=SIDEBAR_BG, fg=RED_COLOR, font=("Arial", 10, "normal"), anchor="w", bd=0, padx=15, pady=10, command=exit_app, cursor="hand2", activebackground=RED_COLOR, activeforeground="#FFFFFF")
btn_exit.pack(fill="x", padx=10, pady=4)

# Main Container UI
content_container = tk.Frame(root, bg=BG_COLOR)
content_container.pack(side="right", fill="both", expand=True)


def switch_view(view_name):
    global current_active_view, refresh_timer_id, last_fetched_data
    current_active_view = view_name

    # Cancel refresh timer if active
    if refresh_timer_id:
        try:
            root.after_cancel(refresh_timer_id)
        except Exception:
            pass
        refresh_timer_id = None

    # Update active styling for menu buttons
    for v_name, btn in menu_buttons.items():
        if v_name == view_name:
            btn.config(bg=ACCENT_BLUE, fg="#FFFFFF", font=("Arial", 10, "bold"))
        else:
            btn.config(bg=SIDEBAR_BG, fg=TEXT_DARK, font=("Arial", 10, "normal"))

    # Clear current content container
    for widget in content_container.winfo_children():
        widget.destroy()

    # Reset data cache on view switch so dashboard refreshes cleanly when shown
    last_fetched_data = None

    if view_name == "Dashboard":
        render_dashboard_view()
    elif view_name == "Transactions":
        DATAClass(content_container, on_back=lambda: switch_view("Dashboard"))
    elif view_name == "History":
        HistoryApp(content_container, on_back=lambda: switch_view("Dashboard"))
    elif view_name == "Account":
        AdminProfileApp(content_container, on_back=lambda: switch_view("Dashboard"))


def render_dashboard_view():
    main = tk.Frame(content_container, bg=BG_COLOR)
    main.pack(fill="both", expand=True, padx=35, pady=25)

    header = tk.Frame(main, bg=BG_COLOR)
    header.pack(fill="x", pady=(0, 15))

    title_frame = tk.Frame(header, bg=BG_COLOR)
    title_frame.pack(side="left")

    tk.Label(title_frame, text="Dashboard Overview", font=("Arial", 22, "bold"), bg=BG_COLOR, fg=TEXT_DARK).pack(anchor="w")
    tk.Label(title_frame, text=f"Welcome back, {ACTIVE_USER['username']}", font=("Arial", 10), bg=BG_COLOR, fg=TEXT_GRAY).pack(anchor="w", pady=(2, 0))

    right_header = tk.Frame(header, bg=BG_COLOR)
    right_header.pack(side="right")

    tk.Label(right_header, text="🔔", font=("Arial", 14), bg=BG_COLOR, fg=TEXT_DARK).pack(side="left", padx=15)

    profile_frame = tk.Frame(right_header, bg=CARD_BG, highlightbackground="#DCDCDC", highlightthickness=1, padx=12, pady=6, cursor="hand2")
    profile_frame.pack(side="left", padx=(10, 0))
    profile_frame.bind("<Button-1>", lambda e: switch_view("Account"))

    lbl_icon = tk.Label(profile_frame, text="👤", font=("Arial", 14), bg=CARD_BG, fg=ACCENT_BLUE, cursor="hand2")
    lbl_icon.pack(side="left", padx=(0, 8))
    lbl_icon.bind("<Button-1>", lambda e: switch_view("Account"))

    info_frame = tk.Frame(profile_frame, bg=CARD_BG, cursor="hand2")
    info_frame.pack(side="left")
    info_frame.bind("<Button-1>", lambda e: switch_view("Account"))

    lbl_name = tk.Label(info_frame, text=ACTIVE_USER["username"], font=("Arial", 9, "bold"), bg=CARD_BG, fg=TEXT_DARK, cursor="hand2")
    lbl_name.pack(anchor="w")
    lbl_name.bind("<Button-1>", lambda e: switch_view("Account"))

    lbl_role = tk.Label(info_frame, text=ACTIVE_USER["email"], font=("Arial", 8), bg=CARD_BG, fg=TEXT_GRAY, cursor="hand2")
    lbl_role.pack(anchor="w")
    lbl_role.bind("<Button-1>", lambda e: switch_view("Account"))

    top_cards_frame = tk.Frame(main, bg=BG_COLOR)
    top_cards_frame.pack(fill="x", pady=10)

    bal_card = tk.Frame(top_cards_frame, bg=CARD_BG, padx=20, pady=15, highlightbackground="#DCDCDC", highlightthickness=1)
    bal_card.pack(side="left", fill="both", expand=True, padx=(0, 10))

    tk.Label(bal_card, text="TOTAL BALANCE", bg=CARD_BG, fg=TEXT_GRAY, font=("Arial", 9, "bold")).pack(anchor="w")
    lbl_tot_bal = tk.Label(bal_card, text="₹0.00", bg=CARD_BG, fg=TEXT_DARK, font=("Arial", 22, "bold"))
    lbl_tot_bal.pack(anchor="w", pady=5)
    tk.Label(bal_card, text="↗ Live balance from database", bg=CARD_BG, fg=GREEN_COLOR, font=("Arial", 9)).pack(anchor="w")

    split_cards = tk.Frame(top_cards_frame, bg=BG_COLOR)
    split_cards.pack(side="right", fill="both", expand=True, padx=(10, 0))

    in_card = tk.Frame(split_cards, bg=CASH_IN_BG, padx=15, pady=15)
    in_card.pack(side="left", fill="both", expand=True, padx=(0, 5))
    tk.Label(in_card, text="↓ CASH IN", bg=CASH_IN_BG, fg=GREEN_COLOR, font=("Arial", 9, "bold")).pack(anchor="w")
    lbl_cash_in = tk.Label(in_card, text="₹0.00", bg=CASH_IN_BG, fg=TEXT_DARK, font=("Arial", 16, "bold"))
    lbl_cash_in.pack(anchor="w", pady=4)

    out_card = tk.Frame(split_cards, bg=CASH_OUT_BG, padx=15, pady=15)
    out_card.pack(side="right", fill="both", expand=True, padx=(5, 0))
    tk.Label(out_card, text="↑ CASH OUT", bg=CASH_OUT_BG, fg=RED_COLOR, font=("Arial", 9, "bold")).pack(anchor="w")
    lbl_cash_out = tk.Label(out_card, text="₹0.00", bg=CASH_OUT_BG, fg=TEXT_DARK, font=("Arial", 16, "bold"))
    lbl_cash_out.pack(anchor="w", pady=4)

    filter_frame = tk.Frame(main, bg=BG_COLOR)
    filter_frame.pack(fill="x", pady=15)

    tabs_sub = tk.Frame(filter_frame, bg=BG_COLOR)
    tabs_sub.pack(side="left")

    tk.Label(tabs_sub, text="    Daily    ", bg=ACCENT_BLUE, fg="#FFFFFF", font=("Arial", 9, "bold"), padx=10, pady=5).pack(side="left")

    btn_add_entry = tk.Button(filter_frame, text="+ Add Entry", bg=ACCENT_BLUE, fg="#FFFFFF", font=("Arial", 10, "bold"), bd=0, padx=15, pady=5, command=lambda: switch_view("Transactions"), cursor="hand2")
    btn_add_entry.pack(side="right")

    trans_section = tk.Frame(main, bg=CARD_BG, padx=20, pady=15, highlightbackground="#DCDCDC", highlightthickness=1)
    trans_section.pack(fill="both", expand=True, pady=5)
    trans_section.pack_propagate(False)

    trans_header = tk.Frame(trans_section, bg=CARD_BG)
    trans_header.pack(fill="x", pady=(0, 10))

    lbl_recent_title = tk.Label(trans_header, text="Recent Transactions", bg=CARD_BG, fg=TEXT_DARK, font=("Arial", 11, "bold"))
    lbl_recent_title.pack(side="left")

    right_links = tk.Frame(trans_header, bg=CARD_BG)
    right_links.pack(side="right")

    lbl_refresh = tk.Label(right_links, text="🔄 Refresh", bg=CARD_BG, fg=ACCENT_BLUE, font=("Arial", 9, "bold"), cursor="hand2")
    lbl_refresh.pack(side="left", padx=10)

    lbl_see_all = tk.Label(right_links, text="See all", bg=CARD_BG, fg=ACCENT_BLUE, font=("Arial", 9), cursor="hand2")
    lbl_see_all.pack(side="left")
    lbl_see_all.bind("<Button-1>", lambda e: switch_view("History"))

    trans_list_container = tk.Frame(trans_section, bg=CARD_BG)
    trans_list_container.pack(fill="both", expand=True)

    def refresh_dashboard():
        global refresh_timer_id, last_fetched_data

        if current_active_view != "Dashboard":
            return

        tot_bal, c_in, c_out, transactions = get_dashboard_data()
        current_data = (tot_bal, c_in, c_out, transactions)

        if current_data != last_fetched_data:
            last_fetched_data = current_data
            
            lbl_tot_bal.config(text=format_currency(tot_bal))
            lbl_cash_in.config(text=format_currency(c_in))
            lbl_cash_out.config(text=format_currency(c_out))

            for widget in trans_list_container.winfo_children():
                widget.destroy()

            if not transactions:
                tk.Label(trans_list_container, text="No transactions found. Add a new entry!", bg=CARD_BG, fg=TEXT_GRAY, font=("Arial", 9)).pack(pady=20)
            else:
                for serial_no, title, date_str, amount, is_pos in transactions[:6]:
                    item_frame = tk.Frame(trans_list_container, bg=CARD_BG)
                    item_frame.pack(fill="x", pady=6)

                    left_sub = tk.Frame(item_frame, bg=CARD_BG)
                    left_sub.pack(side="left")

                    tk.Label(left_sub, text=serial_no, fg=ACCENT_BLUE, bg="#F0F2F5", font=("Arial", 9, "bold"), padx=6, pady=3).pack(side="left", padx=(0, 8))
                    tk.Label(left_sub, text=date_str, fg=TEXT_GRAY, bg=CARD_BG, font=("Arial", 8)).pack(side="left", padx=(0, 10))

                    text_sub = tk.Frame(left_sub, bg=CARD_BG)
                    text_sub.pack(side="left")

                    tk.Label(text_sub, text=title, fg=TEXT_DARK, bg=CARD_BG, font=("Arial", 9, "bold")).pack(anchor="w")

                    amt_color = GREEN_COLOR if is_pos else RED_COLOR
                    tk.Label(item_frame, text=amount, fg=amt_color, bg=CARD_BG, font=("Arial", 10, "bold")).pack(side="right")

        # Check for changes every 3 seconds silently
        refresh_timer_id = root.after(3000, refresh_dashboard)

    lbl_refresh.bind("<Button-1>", lambda e: refresh_dashboard())
    refresh_dashboard()


# Initial View setup
switch_view("Dashboard")

root.mainloop()
