
import sqlite3
import json

from datetime import datetime, timezone


DATABASE = "webhook_events.db"


def initialize_database():
    with sqlite3.connect(DATABASE) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS webhook_events (
                event_id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                received_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_reference TEXT PRIMARY KEY,
                event_id TEXT NOT NULL,
                merchant_reference TEXT,
                terminal_serial TEXT,
                amount INTEGER,
                transaction_type TEXT,
                transaction_status TEXT,
                response_code TEXT,
                response_message TEXT,
                transaction_time TEXT,
                customer_name TEXT,
                customer_phone TEXT,
                narration TEXT,
                FOREIGN KEY (event_id)
                    REFERENCES webhook_events(event_id)
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_reference TEXT UNIQUE NOT NULL,
                customer_name TEXT,
                customer_phone TEXT,
                total_amount INTEGER NOT NULL,
                payment_status TEXT NOT NULL DEFAULT 'PENDING',
                order_status TEXT NOT NULL DEFAULT 'PENDING',
                merchant_reference TEXT UNIQUE,
                created_at TEXT NOT NULL
            )
            """)

        #List comprehension: second element.
        columns = [
                row[1]
                for row in connection.execute("PRAGMA table_info(orders)")
        ]

        if "payment_transaction_reference" not in columns:
                connection.execute("""
                    ALTER TABLE orders
                    ADD COLUMN payment_transaction_reference TEXT
        """)
        
        #Prevent duplicate order
        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_orders_payment_transaction_reference
            ON orders(payment_transaction_reference)
            WHERE payment_transaction_reference IS NOT NULL
        """)

         # Individual items belonging to an order.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit TEXT NOT NULL,
                protein_name TEXT,
                unit_price INTEGER NOT NULL,
                line_total INTEGER NOT NULL, 
                FOREIGN KEY (order_id)
                    REFERENCES orders(order_id)
            )
        """)
        columns = [
        row[1]
        for row in connection.execute(
            "PRAGMA table_info(order_items)"
        ).fetchall()
    ]

        if "protein_name" not in columns:
            connection.execute(
                "ALTER TABLE order_items ADD COLUMN protein_name TEXT"
            )

def save_event(event_id, event_type, payload):
    with sqlite3.connect(DATABASE) as connection:
        cursor = connection.execute("""
            INSERT OR IGNORE INTO webhook_events (
                event_id,
                event_type,
                payload,
                received_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            event_id,
            event_type,
            json.dumps(payload),
            datetime.now(timezone.utc).isoformat()
        ))

        return cursor.rowcount == 1


def save_transaction(event_id, transaction):
    with sqlite3.connect(DATABASE) as connection:
        connection.execute("""
            INSERT OR IGNORE INTO transactions (
                transaction_reference,
                event_id,
                merchant_reference,
                terminal_serial,
                amount,
                transaction_type,
                transaction_status,
                response_code,
                response_message,
                transaction_time,
                customer_name,
                customer_phone,
                narration
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            transaction.get("transactionReference"),
            event_id,
            transaction.get("merchantReference"),
            transaction.get("terminalSerial"),
            transaction.get("amount"),
            transaction.get("transactionType"),
            transaction.get("transactionStatus"),
            transaction.get("responseCode"),
            transaction.get("responseMessage"),
            transaction.get("transactionTime"),
            transaction.get("customerName"),
            transaction.get("customerPhone"),
            transaction.get("narration")
        ))
