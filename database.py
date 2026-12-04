
import sqlite3
import os
from pathlib import Path
from datetime import datetime

DATABASE_NAME = os.environ.get(
    "DATABASE_PATH",
    "queueless.db"
)


def get_connection():

    database_path = Path(DATABASE_NAME)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_NAME,
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection


def initialize_database():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT UNIQUE NOT NULL,
                customer_name TEXT NOT NULL,
                service TEXT NOT NULL,
                priority INTEGER DEFAULT 0,
                status TEXT DEFAULT 'Waiting',
                created_at TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT,
                cancel_secret_hash TEXT
            )
        """)

        cursor.execute("PRAGMA table_info(customers)")
        columns = [
            column["name"] for column in cursor.fetchall()
        ]

        if "completed_at" not in columns:
            cursor.execute("""
                ALTER TABLE customers ADD COLUMN completed_at TEXT
            """)

        if "started_at" not in columns:
            cursor.execute("""
                ALTER TABLE customers ADD COLUMN started_at TEXT
            """)

        if "cancel_secret_hash" not in columns:
            cursor.execute("""
                ALTER TABLE customers ADD COLUMN cancel_secret_hash TEXT
            """)

        connection.commit()

    finally:
        connection.close()

    print("QueueLess database initialized successfully!")


def save_customer(token_data, cancel_secret_hash):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO customers
            (
                token,
                customer_name,
                service,
                priority,
                status,
                created_at,
                cancel_secret_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            token_data["token"],
            token_data["customer"],
            token_data["service"],
            int(token_data["priority"]),
            token_data["status"],
            token_data["created_at"],
            cancel_secret_hash
        ))

        connection.commit()

    finally:
        connection.close()


def get_cancel_secret_hash(token):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT cancel_secret_hash
            FROM customers
            WHERE token = ?
        """, (token,))

        row = cursor.fetchone()

        return row["cancel_secret_hash"] if row else None

    finally:
        connection.close()


def update_customer_status(token, status):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        if status == "Serving":

            started_at = datetime.now().isoformat()

            cursor.execute("""
                UPDATE customers
                SET status = ?, started_at = ?
                WHERE token = ?
            """, (status, started_at, token))

        elif status == "Completed":

            completed_at = datetime.now().isoformat()

            cursor.execute("""
                UPDATE customers
                SET status = ?, completed_at = ?
                WHERE token = ?
            """, (status, completed_at, token))

        else:

            cursor.execute("""
                UPDATE customers
                SET status = ?
                WHERE token = ?
            """, (status, token))

        connection.commit()

    finally:
        connection.close()


def get_all_customers():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                token,
                customer_name,
                service,
                priority,
                status,
                created_at,
                started_at,
                completed_at
            FROM customers
            ORDER BY id ASC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_customer(token):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                token,
                customer_name,
                service,
                priority,
                status,
                created_at,
                started_at,
                completed_at
            FROM customers
            WHERE token = ?
        """, (token,))

        customer = cursor.fetchone()

        return dict(customer) if customer else None

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
