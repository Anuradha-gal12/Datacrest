import sqlite3


def create_single_database():
  # A single database file will be created for all data.
  conn = sqlite3.connect("cashbook.db")
  cursor = conn.cursor()

  # 1. Table for transactions (Cash In / Cash Out).
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            amount REAL,
            date TEXT
        )
    """)

  # 2. Additional tables, such as Account or Profile, can also be created here.
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            balance REAL
        )
    """)

  conn.commit()
  conn.close()
  print("All tables were created successfully in the single 'cashbook.db' file!")


if __name__ == "__main__":
  create_single_database()
