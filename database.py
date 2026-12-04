
import sqlite3
from datetime import datetime

DATABASE_NAME = "queueless.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():

    connection = get_connection()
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
            completed_at TEXT
        )
    """)

    cursor.execute("PRAGMA table_info(customers)")
    columns = [column["name"] for column in cursor.fetchall()]

    if "completed_at" not in columns:
        cursor.execute("""
            ALTER TABLE customers ADD COLUMN completed_at TEXT
        """)

    if "started_at" not in columns:
        cursor.execute("""
            ALTER TABLE customers ADD COLUMN started_at TEXT
        """)

    connection.commit()
    connection.close()

    print("QueueLess database initialized successfully!")


def save_customer(token_data):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO customers
        (token, customer_name, service, priority, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        token_data["token"],
        token_data["customer"],
        token_data["service"],
        int(token_data["priority"]),
        token_data["status"],
        token_data["created_at"]
    ))

    connection.commit()
    connection.close()


def update_customer_status(token, status):

    connection = get_connection()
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
    connection.close()


def get_all_customers():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM customers
        ORDER BY id ASC
    """)

    customers = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return customers


def get_customer(token):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM customers
        WHERE token = ?
    """, (token,))

    customer = cursor.fetchone()

    connection.close()

    return dict(customer) if customer else None


if __name__ == "__main__":
    initialize_database()
