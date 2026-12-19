import sqlite3
import tkinter as tk
from tkinter import messagebox


def init_db():
  conn = sqlite3.connect("datacrest.db")
  cursor = conn.cursor()
  # યુઝર્સ ટેબલ બનાવવું (જો ન હોય તો)
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
    """)
  # ડિફોલ્ટ એડમિન ચેક કરીને ઉમેરવો (Username: admin, Password: 12345)
  cursor.execute("SELECT * FROM users WHERE username = ?", ("admin",))
  if not cursor.fetchone():
    cursor.execute(
        "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
        ("admin", "12345", "admin"),
    )
    conn.commit()
  conn.close()


class AdminLoginApp:

  def __init__(self, root):
    self.root = root
    self.root.title("DATA CREST - Admin Portal")

    # ફુલ સ્ક્રીન સેટ કરવા માટે
    self.root.state("zoomed")  # Windows માટે ફુલ સ્ક્રીન
    # જો Linux/Mac હોય તો આ વાપરી શકાય: self.root.attributes('-zoomed', True)

    # બેકગ્રાઉન્ડ કલર (આખો ડાહર/વિન્ડો)
    self.root.configure(bg="#f4f6f9")

    # Esc બટન દબાવવાથી ફુલ સ્ક્રીન કેન્સલ થાય તે માટે
    self.root.bind("<Escape>", lambda e: self.root.destroy())

    # સેન્ટરમાં બોક્સ (Frame) લાવવા માટે Main Container
    container = tk.Frame(self.root, bg="#f4f6f9")
    container.pack(expand=True)

    # લોગિન કાર્ડ ફ્રેમ (વચ્ચેનું બોક્સ)
    card_frame = tk.Frame(
        container, bg="white", bd=2, relief="groove", padx=40, pady=40
    )
    card_frame.pack(padx=20, pady=20)

    # ટાઇટલ
    title_label = tk.Label(
        card_frame,
        text="Admin Login",
        font=("Arial", 22, "bold"),
        bg="white",
        fg="#1e293b",
    )
    title_label.pack(pady=(0, 25))

    # Username Field
    user_label = tk.Label(
        card_frame,
        text="Username",
        font=("Arial", 11, "bold"),
        bg="white",
        fg="#475569",
        anchor="w",
    )
    user_label.pack(fill="x", pady=(0, 5))

    self.username_entry = tk.Entry(
        card_frame,
        font=("Arial", 12),
        width=25,
        relief="solid",
        bd=1,
        bg="#f8fafc",
    )
    self.username_entry.pack(ipady=5, pady=(0, 15))
    self.username_entry.focus()

    # Password Field
    pass_label = tk.Label(
        card_frame,
        text="Password",
        font=("Arial", 11, "bold"),
        bg="white",
        fg="#475569",
        anchor="w",
    )
    pass_label.pack(fill="x", pady=(0, 5))

    self.password_entry = tk.Entry(
        card_frame,
        font=("Arial", 12),
        width=25,
        show="*",
        relief="solid",
        bd=1,
        bg="#f8fafc",
    )
    self.password_entry.pack(ipady=5, pady=(0, 25))

    # Enter કી દબાવવાથી લોગિન થાય તે માટે બાઈન્ડિંગ
    self.password_entry.bind("<Return>", lambda e: self.verify_admin_login())

    # Login Button
    login_btn = tk.Button(
        card_frame,
        text="Login",
        font=("Arial", 12, "bold"),
        bg="#2563eb",
        fg="white",
        activebackground="#1d4ed8",
        activeforeground="white",
        relief="flat",
        cursor="hand2",
        command=self.verify_admin_login,
    )
    login_btn.pack(fill="x", ipady=8)

  def verify_admin_login(self):
    username = self.username_entry.get().strip()
    password = self.password_entry.get().strip()

    if not username or not password:
      messagebox.showerror(
          "Error", "બધા જ ફીલ્ડ ભરવા જરૂરી છે!", parent=self.root
      )
      return

    try:
      # ડેટાબેઝ સાથે કનેક્શન (તમારી DATA CREST ડેટાબેઝ ફાઇલ મુજબ)
      conn = sqlite3.connect("datacrest.db")
      cursor = conn.cursor()

      # એડમિન રોલ ચેક કરવો
      cursor.execute(
          "SELECT * FROM users WHERE username = ? AND password = ? AND role = ?",
          (username, password, "admin"),
      )
      admin_record = cursor.fetchone()
      conn.close()

      if admin_record:
        messagebox.showinfo(
            "Success",
            f"સ્વાગત છે, એડમિન {username}!",
            parent=self.root,
        )
        self.open_admin_dashboard()
      else:
        messagebox.showerror(
            "Access Denied",
            "ખોટું યુઝરનામ, પાસવર્ડ અથવા એડમિન પરમિશન નથી!",
            parent=self.root,
        )

    except Exception as e:
      messagebox.showerror("Database Error", str(e), parent=self.root)

  def open_admin_dashboard(self):
    self.root.destroy()
    print("Admin Dashboard ખુલી રહ્યું છે...")
    # TODO: અહી તમારું એડમિન ડેશબોર્ડ પેજ કોલ કરાવી દેવું.


if __name__ == "__main__":
  init_db()  # ડેટાબેઝ સેટઅપ અને ડિફોલ્ટ એડમિન બનાવવા માટે
  root = tk.Tk()
  app = AdminLoginApp(root)
  root.mainloop()
