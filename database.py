"""Saves and loads BuyWise transactions with SQLite."""
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).with_name("buywise.db")

STATUSES = ["direncanakan", "spontan"]
REASONS = ["kebutuhan", "keinginan", "promosi", "media sosial", "emosi"]


def _connect(db_path):
    """Open the database and create the table if it does not exist yet."""
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            item     TEXT    NOT NULL,
            category TEXT    NOT NULL,
            price    INTEGER NOT NULL CHECK (price > 0),
            date     TEXT    NOT NULL,
            status   TEXT,
            reason   TEXT
        )
    """)
    return conn


def add_transaction(item, category, price, day=None, status=None,
                    reason=None, db_path=DB_PATH):
    """Save one purchase and return its id. status and reason are optional."""
    item, category = item.strip(), category.strip()
    if not item or not category:
        raise ValueError("Item and category are required.")
    if price <= 0:
        raise ValueError("Price must be more than 0.")
    if status is not None and status not in STATUSES:
        raise ValueError(f"Status must be one of {STATUSES}")
    if reason is not None and reason not in REASONS:
        raise ValueError(f"Reason must be one of {REASONS}")

    day = (day or date.today()).isoformat()
    with closing(_connect(db_path)) as conn, conn:
        cur = conn.execute(
            "INSERT INTO transactions "
            "(item, category, price, date, status, reason) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (item, category, int(price), day, status, reason),
        )
        return cur.lastrowid


def load_transactions(month=None, db_path=DB_PATH):
    """Return purchases as a DataFrame. month looks like "2026-12"."""
    query, params = "SELECT * FROM transactions", ()
    if month:
        query += " WHERE substr(date, 1, 7) = ?"
        params = (month,)
    query += " ORDER BY date DESC, id DESC"
    with closing(_connect(db_path)) as conn:
        return pd.read_sql_query(query, conn, params=params)


def delete_transaction(transaction_id, db_path=DB_PATH):
    """Delete one purchase. Returns True if it existed."""
    with closing(_connect(db_path)) as conn, conn:
        cur = conn.execute("DELETE FROM transactions WHERE id = ?",
                           (int(transaction_id),))
        return cur.rowcount == 1
