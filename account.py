import os
import sqlite3
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
from auth import connect, current_user, init_database


class AdminProfileApp:

    def __init__(self, root, on_back=None):
        self.root = root
        self.on_back = on_back
        if isinstance(root, (tk.Tk, tk.Toplevel)):
            self.root.title("DATA CREST - User Profile")
            self.root.geometry("440x500")  # Geometry nani kari didhi che
        self.root.config(bg="#0B0F19")
        if isinstance(root, (tk.Tk, tk.Toplevel)):
            self.root.resizable(False, False)

        # Database mathi user profile data load karo
        self.load_profile_data()

        # --- Top Header ---
        header_frame = tk.Frame(root, bg="#0B0F19")
        header_frame.pack(fill="x", padx=20, pady=15)

        # Back Button to Dashboard
        lbl_back = tk.Label(
            header_frame,
            text="←",
            font=("Arial", 16),
            bg="#0B0F19",
            fg="white",
            cursor="hand2",
        )
        lbl_back.pack(side="left")
        lbl_back.bind("<Button-1>", self.open_dashboard)

        tk.Label(
            header_frame,
            text="User Profile",
            font=("Arial", 16, "bold"),
            bg="#0B0F19",
            fg="white",
        ).pack(side="left", padx=12)

        # --- Profile Content Container ---
        container = tk.Frame(root, bg="#0B0F19")
        container.pack(fill="both", expand=True, padx=25, pady=5)

        # Profile Avatar / Icon
        avatar_frame = tk.Frame(container, bg="#0B0F19")
        avatar_frame.pack(pady=10)

        tk.Label(
            avatar_frame,
            text="👤",
            font=("Arial", 30),
            bg="#121826",
            fg="#4A6CF7",
            padx=20,
            pady=10,
            relief="flat",
        ).pack()

        # Full Name Label (Dynamic from DB)
        self.lbl_fullname = tk.Label(
            container,
            text=self.fullname_val,
            font=("Arial", 14, "bold"),
            bg="#0B0F19",
            fg="white",
        )
        self.lbl_fullname.pack(pady=(3, 2))

        tk.Label(
            container,
            text="Saved Contact Profile",
            font=("Arial", 9),
            bg="#0B0F19",
            fg="#8A94A6",
        ).pack(pady=(0, 15))

        # --- Details Card ---
        card_frame = tk.Frame(container, bg="#121826", padx=15, pady=15)
        card_frame.pack(fill="x", pady=5)

        self.create_info_row(card_frame, "Username:", self.username_val)
        self.create_info_row(card_frame, "Gmail:", self.gmail_val)

        # --- Action Buttons Frame (Side-by-Side) ---
        btn_frame = tk.Frame(container, bg="#0B0F19")
        btn_frame.pack(fill="x", pady=15)

        btn_save = tk.Button(
            btn_frame,
            text="Save Contact",
            command=self.save_contact,
            bg="#4A6CF7",
            fg="white",
            font=("Arial", 9, "bold"),
            relief="flat",
            cursor="hand2",
        )
        btn_save.pack(side="left", fill="x", expand=True, padx=(0, 5), ipady=8)

        btn_update = tk.Button(
            btn_frame,
            text="Update",
            command=self.open_update_window,
            bg="#198754",
            fg="white",
            font=("Arial", 9, "bold"),
            relief="flat",
            cursor="hand2",
        )
        btn_update.pack(side="right", fill="x", expand=True, padx=(5, 0), ipady=8)

    def load_profile_data(self):
        init_database()
        user = current_user()
        self.fullname_val = user["username"] if user else "No user logged in"
        self.username_val = f"@{user['username']}" if user else "@username"
        self.gmail_val = user["email"] if user and "email" in user else "N/A"

        try:
            if not user:
                return
            conn = connect()
            cursor = conn.cursor()
            
            # Fetch user email from users table
            cursor.execute("SELECT email FROM users WHERE id = ?", (user["id"],))
            u_row = cursor.fetchone()
            if u_row and u_row[0]:
                self.gmail_val = u_row[0]

            # Get client details
            cursor.execute(
                "SELECT first_name, last_name, username FROM clients WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user["id"],)
            )
            row = cursor.fetchone()
            conn.close()

            if row:
                fname, lname, uname = row
                self.fullname_val = f"{fname} {lname if lname else ''}".strip()
                self.username_val = (
                    f"@{uname}"
                    if uname and not uname.startswith("@")
                    else (uname if uname else "@none")
                )
        except Exception as e:
            print("Error loading profile from database:", e)

    def create_info_row(self, parent, label_text, value_text):
        row = tk.Frame(parent, bg="#121826")
        row.pack(fill="x", pady=6)

        tk.Label(
            row,
            text=label_text,
            font=("Arial", 9, "bold"),
            bg="#121826",
            fg="#8A94A6",
            width=10,
            anchor="w",
        ).pack(side="left")

        tk.Label(
            row,
            text=value_text,
            font=("Arial", 9),
            bg="#121826",
            fg="white",
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    # Back to Dashboard Function
    def open_dashboard(self, event=None):
        if self.on_back:
            self.on_back()
        else:
            self.root.destroy()

    def save_contact(self):
        messagebox.showinfo("Success", "Contact details saved successfully!")

    def open_update_window(self):
        user = current_user()
        if not user:
            messagebox.showerror("Error", "No user logged in!")
            return

        update_win = tk.Toplevel(self.root)
        update_win.title("Update Gmail & Password")
        update_win.geometry("380x380")
        update_win.config(bg="#0B0F19")
        update_win.resizable(False, False)
        update_win.grab_set()

        tk.Label(
            update_win,
            text="Update Credentials",
            font=("Arial", 12, "bold"),
            bg="#0B0F19",
            fg="white",
        ).pack(pady=12)

        form_frame = tk.Frame(update_win, bg="#0B0F19", padx=15)
        form_frame.pack(fill="x", padx=5)

        # New Gmail
        tk.Label(
            form_frame,
            text="New Gmail:",
            font=("Arial", 9, "bold"),
            bg="#0B0F19",
            fg="#8A94A6",
            anchor="w",
        ).pack(fill="x", pady=(2, 2))
        
        entry_email = tk.Entry(
            form_frame,
            font=("Arial", 9),
            bg="#121826",
            fg="white",
            insertbackground="white",
        )
        entry_email.pack(fill="x", ipady=3, pady=(0, 6))
        entry_email.insert(0, self.gmail_val if self.gmail_val != "N/A" else "")

        # Old Password
        tk.Label(
            form_frame,
            text="Old Password (Required):",
            font=("Arial", 9, "bold"),
            bg="#0B0F19",
            fg="#8A94A6",
            anchor="w",
        ).pack(fill="x", pady=(2, 2))
        
        entry_old_pass = tk.Entry(
            form_frame,
            font=("Arial", 9),
            bg="#121826",
            fg="white",
            insertbackground="white",
            show="*",
        )
        entry_old_pass.pack(fill="x", ipady=3, pady=(0, 6))

        # New Password
        tk.Label(
            form_frame,
            text="New Password:",
            font=("Arial", 9, "bold"),
            bg="#0B0F19",
            fg="#8A94A6",
            anchor="w",
        ).pack(fill="x", pady=(2, 2))
        
        entry_new_pass = tk.Entry(
            form_frame,
            font=("Arial", 9),
            bg="#121826",
            fg="white",
            insertbackground="white",
            show="*",
        )
        entry_new_pass.pack(fill="x", ipady=3, pady=(0, 8))

        def save_updates():
            new_email = entry_email.get().strip()
            old_pass = entry_old_pass.get().strip()
            new_pass = entry_new_pass.get().strip()

            if not new_email:
                messagebox.showerror("Error", "Gmail cannot be empty!", parent=update_win)
                return

            if not old_pass:
                messagebox.showerror("Error", "Please enter your Old Password!", parent=update_win)
                return

            try:
                conn = connect()
                cursor = conn.cursor()
                
                # Check old password from database
                cursor.execute("SELECT password FROM users WHERE id = ?", (user["id"],))
                db_row = cursor.fetchone()

                if not db_row or db_row[0] != old_pass:
                    conn.close()
                    messagebox.showerror("Error", "Incorrect Old Password!", parent=update_win)
                    return

                # Update email and/or new password
                if new_pass:
                    cursor.execute(
                        "UPDATE users SET email = ?, password = ? WHERE id = ?",
                        (new_email, new_pass, user["id"]),
                    )
                else:
                    cursor.execute(
                        "UPDATE users SET email = ? WHERE id = ?",
                        (new_email, user["id"]),
                    )
                conn.commit()
                conn.close()

                messagebox.showinfo(
                    "Success", 
                    "Password updated successfully!\nPlease log in again with your new credentials.", 
                    parent=update_win
                )
                update_win.destroy()
                
                # Close the application/window so user logs in with new password
                self.root.destroy()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to update: {e}", parent=update_win)

        tk.Button(
            update_win,
            text="Save & Re-Login",
            command=save_updates,
            bg="#4A6CF7",
            fg="white",
            font=("Arial", 9, "bold"),
            relief="flat",
            cursor="hand2",
        ).pack(fill="x", padx=25, pady=5, ipady=6)

    def refresh_profile(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        AdminProfileApp(self.root)


if __name__ == "__main__":
    root = tk.Tk()
    app = AdminProfileApp(root)
    root.mainloop()
