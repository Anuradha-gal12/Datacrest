import os
import sqlite3
import sys
import tkinter as tk
from tkinter import messagebox
from auth import connect, current_user, init_database


class AdminProfileApp(tk.Frame):  # tk.Tk() / tk.Toplevel na badle tk.Frame thi inherit karyu

    def __init__(self, parent, controller=None):
        super().__init__(parent, bg="#0B0F19")
        self.controller = controller
        
        # Database mathi user profile data load karo
        self.load_profile_data()

        # --- Top Header ---
        header_frame = tk.Frame(self, bg="#0B0F19")
        header_frame.pack(fill="x", padx=25, pady=20)

        # Back Button to Dashboard
        lbl_back = tk.Label(
            header_frame,
            text="←",
            font=("Arial", 18),
            bg="#0B0F19",
            fg="white",
            cursor="hand2",
        )
        lbl_back.pack(side="left")
        lbl_back.bind("<Button-1>", self.open_dashboard)

        tk.Label(
            header_frame,
            text="User Profile",
            font=("Arial", 18, "bold"),
            bg="#0B0F19",
            fg="white",
        ).pack(side="left", padx=15)

        # --- Profile Content Container ---
        container = tk.Frame(self, bg="#0B0F19")
        container.pack(fill="both", expand=True, padx=30, pady=10)

        # Profile Avatar / Icon
        avatar_frame = tk.Frame(container, bg="#0B0F19")
        avatar_frame.pack(pady=15)

        tk.Label(
            avatar_frame,
            text="👤",
            font=("Arial", 36),
            bg="#121826",
            fg="#4A6CF7",
            padx=25,
            pady=15,
            relief="flat",
        ).pack()

        # Full Name Label (Dynamic from DB)
        self.lbl_fullname = tk.Label(
            container,
            text=self.fullname_val,
            font=("Arial", 16, "bold"),
            bg="#0B0F19",
            fg="white",
        )
        self.lbl_fullname.pack(pady=(5, 2))

        tk.Label(
            container,
            text="Saved Contact Profile",
            font=("Arial", 10),
            bg="#0B0F19",
            fg="#8A94A6",
        ).pack(pady=(0, 20))

        # --- Details Card ---
        card_frame = tk.Frame(container, bg="#121826", padx=20, pady=20)
        card_frame.pack(fill="x", pady=10)

        self.create_info_row(card_frame, "Username:", self.username_val)
        self.create_info_row(card_frame, "Country:", self.country_val)
        self.create_info_row(card_frame, "Phone:", self.phone_val)

        # --- Refresh/Reload Button ---
        btn_refresh = tk.Button(
            container,
            text="Refresh Profile",
            command=self.refresh_profile,
            bg="#4A6CF7",
            fg="white",
            font=("Arial", 11, "bold"),
            relief="flat",
            cursor="hand2",
        )
        btn_refresh.pack(fill="x", pady=25, ipady=10)

    def load_profile_data(self):
        init_database()
        user = current_user()
        # Account details are always for the currently logged-in user.
        self.fullname_val = user["username"] if user else "No user logged in"
        self.username_val = f"@{user['username']}" if user else "@username"
        self.country_val = "N/A"
        self.phone_val = user["email"] if user else "N/A"

        try:
            if not user:
                return
            conn = connect()
            cursor = conn.cursor()
            # Get the latest saved client/user
            cursor.execute(
                "SELECT first_name, last_name, username, country, phone FROM clients WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user["id"],)
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                fname, lname, uname, country, phone = row
                self.fullname_val = f"{fname} {lname if lname else ''}".strip()
                self.username_val = (
                    f"@{uname}"
                    if uname and not uname.startswith("@")
                    else (uname if uname else "@none")
                )
                self.country_val = country if country else "N/A"
                self.phone_val = phone if phone else "N/A"
        except Exception as e:
            print("Error loading profile from database:", e)

    def create_info_row(self, parent, label_text, value_text):
        row = tk.Frame(parent, bg="#121826")
        row.pack(fill="x", pady=8)

        tk.Label(
            row,
            text=label_text,
            font=("Arial", 10, "bold"),
            bg="#121826",
            fg="#8A94A6",
            width=12,
            anchor="w",
        ).pack(side="left")

        tk.Label(
            row,
            text=value_text,
            font=("Arial", 10),
            bg="#121826",
            fg="white",
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    # Back to Dashboard Function
    def open_dashboard(self, event=None):
        if self.controller:
            self.controller()
        else:
            self.destroy()

    def refresh_profile(self):
        # Rebuild this frame content
        for widget in self.winfo_children():
            widget.destroy()
        
        # Reload constructor content inside self
        self.__init__(self.master, self.controller)
