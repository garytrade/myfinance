# database.py
# This file creates your SQLite database and all 6 tables

import sqlite3
import os

# This finds the ROOT folder (one level up from /app)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "myfinance.db")

# This connects to your database file (creates it at root if it doesn't exist)
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us access columns by name
    return conn


# This creates all 6 tables
def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # TABLE 1: Categories (Food, Salary, Rent, etc.)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            type        TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    # TABLE 2: Transactions (every income or expense)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            amount        REAL NOT NULL,
            type          TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            description   TEXT,
            date          TEXT NOT NULL,
            month         INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
    """)

    # TABLE 3: Monthly Balance (opening & closing per month)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS monthly_balance (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            month            INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            opening_balance  REAL DEFAULT 0.0,
            total_income     REAL DEFAULT 0.0,
            total_expense    REAL DEFAULT 0.0,
            closing_balance  REAL DEFAULT 0.0,
            UNIQUE(month, year)
        )
    """)

    # TABLE 4: Saving Targets (your savings goals)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saving_targets (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            title          TEXT NOT NULL,
            target_amount  REAL NOT NULL,
            saved_amount   REAL DEFAULT 0.0,
            deadline       TEXT,
            status         TEXT DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed', 'cancelled')),
            created_at     TEXT DEFAULT (datetime('now'))
        )
    """)

    # TABLE 5: Notes (personal notes per month)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            month      INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            content    TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # TABLE 6: Logs (tracks every action in the app)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            action          TEXT NOT NULL,
            table_affected  TEXT NOT NULL,
            description     TEXT,
            timestamp       TEXT DEFAULT (datetime('now'))
        )
    """)

    conn.commit()
    conn.close()
    print("✅ All 6 tables created successfully!")


# Helper function to write to logs table automatically
def write_log(action: str, table_affected: str, description: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO logs (action, table_affected, description)
        VALUES (?, ?, ?)
    """, (action, table_affected, description))
    conn.commit()
    conn.close()