
import os
from pathlib import Path
from datetime import datetime

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv


# Load Neon credentials from the project's .env.local file.
ENV_FILE = Path(__file__).resolve().parent / ".env.local"
load_dotenv(ENV_FILE)

DATABASE_URL = os.environ.get("DATABASE_URL")


def get_connection():

    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is missing. Check your .env.local file."
        )

    connection = psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row,
        connect_timeout=15
    )

    return connection


def initialize_database():

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    id SERIAL PRIMARY KEY,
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

            cursor.execute("""
                ALTER TABLE customers
                ADD COLUMN IF NOT EXISTS completed_at TEXT
            """)

            cursor.execute("""
                ALTER TABLE customers
                ADD COLUMN IF NOT EXISTS started_at TEXT
            """)

            cursor.execute("""
                ALTER TABLE customers
                ADD COLUMN IF NOT EXISTS cancel_secret_hash TEXT
            """)

        connection.commit()

    finally:
        connection.close()

    print("QueueLess PostgreSQL database initialized successfully!")


def save_customer(token_data, cancel_secret_hash):

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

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
                VALUES (%s, %s, %s, %s, %s, %s, %s)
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
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT cancel_secret_hash
                FROM customers
                WHERE token = %s
            """, (token,))

            row = cursor.fetchone()

            return row["cancel_secret_hash"] if row else None

    finally:
        connection.close()


def update_customer_status(token, status):

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            if status == "Serving":

                started_at = datetime.now().isoformat()

                cursor.execute("""
                    UPDATE customers
                    SET status = %s, started_at = %s
                    WHERE token = %s
                """, (status, started_at, token))

            elif status == "Completed":

                completed_at = datetime.now().isoformat()

                cursor.execute("""
                    UPDATE customers
                    SET status = %s, completed_at = %s
                    WHERE token = %s
                """, (status, completed_at, token))

            else:

                cursor.execute("""
                    UPDATE customers
                    SET status = %s
                    WHERE token = %s
                """, (status, token))

        connection.commit()

    finally:
        connection.close()


def get_all_customers():

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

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

            return cursor.fetchall()

    finally:
        connection.close()


def get_customer(token):

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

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
                WHERE token = %s
            """, (token,))

            return cursor.fetchone()

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
