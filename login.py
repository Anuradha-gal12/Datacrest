import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from auth import authenticate, current_user, init_database, register_user

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
init_database()

if current_user():
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "main.py")])
    sys.exit()

root = tk.Tk()
root.title("Login - DATA CREST")
root.geometry("500x500")
root.config(bg="#0B1426")
root.resizable(False, False)


def handle_login():
    user = authenticate(ent_identifier.get(), ent_password.get())
    if not user:
        messagebox.showerror("Access Denied", "Username/Gmail and password invalid")
        return
    root.destroy()
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "main.py")])


def open_signup():
    window = tk.Toplevel(root)
    window.title("Create account - DATA CREST")
    window.geometry("420x380")
    window.configure(bg="#111D32")
    window.resizable(False, False)
    fields = {}
    for label, key, hidden in [("Username", "username", False), ("Gmail address", "email", False), ("Password", "password", True), ("Confirm password", "confirm", True)]:
        tk.Label(window, text=label, bg="#111D32", fg="white", font=("Arial", 10, "bold")).pack(anchor="w", padx=35, pady=(15, 4))
        entry = tk.Entry(window, font=("Arial", 11), bg="#1C2E4A", fg="white", insertbackground="white", bd=0, show="*" if hidden else "")
        entry.pack(fill="x", padx=35, ipady=7)
        fields[key] = entry

    def create_account():
        if fields["password"].get() != fields["confirm"].get():
            messagebox.showerror("Error", "Passwords do not match. Please try again.", parent=window)
            return
        ok, result = register_user(fields["username"].get(), fields["email"].get(), fields["password"].get())
        if ok:
            messagebox.showinfo("Success", result, parent=window)
            window.destroy()
        else:
            messagebox.showerror("Cannot create account", result, parent=window)

    tk.Button(window, text="Create account", command=create_account, bg="#4A6CF7", fg="white", font=("Arial", 11, "bold"), bd=0, pady=8).pack(fill="x", padx=35, pady=24)


frame = tk.Frame(root, bg="#111D32")
frame.place(relx=0.5, rely=0.5, anchor="center", width=380, height=395)
tk.Label(frame, text="DATA CREST", font=("Arial", 20, "bold"), bg="#111D32", fg="white").pack(pady=(32, 5))
tk.Label(frame, text="Login to your personal cashbook", font=("Arial", 10), bg="#111D32", fg="#8A94A6").pack(pady=(0, 25))
tk.Label(frame, text="Username or Gmail", font=("Arial", 10, "bold"), bg="#111D32", fg="white").pack(anchor="w", padx=35)
ent_identifier = tk.Entry(frame, font=("Arial", 11), bg="#1C2E4A", fg="white", bd=0, insertbackground="white")
ent_identifier.pack(fill="x", padx=35, ipady=7, pady=(5, 15))
tk.Label(frame, text="Password", font=("Arial", 10, "bold"), bg="#111D32", fg="white").pack(anchor="w", padx=35)
ent_password = tk.Entry(frame, font=("Arial", 11), bg="#1C2E4A", fg="white", bd=0, show="*", insertbackground="white")
ent_password.pack(fill="x", padx=35, ipady=7, pady=(5, 20))
tk.Button(frame, text="Login", command=handle_login, bg="#4A6CF7", fg="white", font=("Arial", 11, "bold"), bd=0, pady=8).pack(fill="x", padx=35)
tk.Button(frame, text="New user? Create account", command=open_signup, bg="#111D32", fg="#91A7FF", activebackground="#111D32", activeforeground="white", bd=0, cursor="hand2").pack(pady=14)
ent_password.bind("<Return>", lambda event: handle_login())

root.mainloop()
