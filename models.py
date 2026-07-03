"""
Database layer for the SmartDine.

We use plain sqlite3 (no ORM) on purpose -- it's the clearest way to see
exactly what SQL is running, which matters when you're learning.
"""

import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")


def get_db():
    """Open a fresh connection. Rows come back as dict-like objects."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create tables if they don't exist yet, and seed some starter data."""
    conn = get_db()
    c = conn.cursor()

    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS tables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_number INTEGER UNIQUE NOT NULL,
            status TEXT NOT NULL DEFAULT 'available'
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            category_id INTEGER,
            is_available INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_id INTEGER NOT NULL,
            customer_email TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            estimated_minutes INTEGER,
            estimated_ready_at TIMESTAMP,
            status_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            archived INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (table_id) REFERENCES tables(id)
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            menu_item_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (menu_item_id) REFERENCES menu_items(id)
        );

        CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            discount_percent REAL NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_id INTEGER NOT NULL,
            subtotal REAL NOT NULL,
            discount REAL NOT NULL DEFAULT 0,
            tax REAL NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'unpaid',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (table_id) REFERENCES tables(id)
        );

        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'staff'
        );
        """
    )
    conn.commit()


    # Upgrade older database.db files that were created before order email/timer support.
    order_columns = [row[1] for row in c.execute("PRAGMA table_info(orders)").fetchall()]
    if "customer_email" not in order_columns:
        c.execute("ALTER TABLE orders ADD COLUMN customer_email TEXT")
    if "estimated_minutes" not in order_columns:
        c.execute("ALTER TABLE orders ADD COLUMN estimated_minutes INTEGER")
    if "estimated_ready_at" not in order_columns:
        c.execute("ALTER TABLE orders ADD COLUMN estimated_ready_at TIMESTAMP")
    if "status_updated_at" not in order_columns:
        c.execute("ALTER TABLE orders ADD COLUMN status_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
    conn.commit()

    # Upgrade older database.db files that were created before email support.
    staff_columns = [row[1] for row in c.execute("PRAGMA table_info(staff)").fetchall()]
    if "email" not in staff_columns:
        c.execute("ALTER TABLE staff ADD COLUMN email TEXT")
        conn.commit()

    c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_staff_email ON staff(email)")
    conn.commit()

    # ---- seed data (only runs once, on an empty database) ----

    if c.execute("SELECT COUNT(*) FROM staff").fetchone()[0] == 0:
        c.execute(
            "INSERT INTO staff (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ("admin", "admin@example.com", generate_password_hash("admin123"), "admin"),
        )

    if c.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        for name in ["Starters", "Main Course", "Drinks", "Desserts"]:
            c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        conn.commit()

        cat_map = {
            row["name"]: row["id"]
            for row in c.execute("SELECT id, name FROM categories").fetchall()
        }

        starter_items = [
            ("Chicken Momo", 180, "Starters"),
            ("Veg Spring Roll", 140, "Starters"),
            ("Veg Chowmein", 150, "Main Course"),
            ("Chicken Curry Set", 320, "Main Course"),
            ("Paneer Butter Masala", 260, "Main Course"),
            ("Coke", 60, "Drinks"),
            ("Masala Tea", 40, "Drinks"),
            ("Lassi", 90, "Drinks"),
            ("Gulab Jamun", 90, "Desserts"),
        ]
        for name, price, cat in starter_items:
            c.execute(
                "INSERT INTO menu_items (name, price, category_id) VALUES (?, ?, ?)",
                (name, price, cat_map[cat]),
            )

    if c.execute("SELECT COUNT(*) FROM tables").fetchone()[0] == 0:
        for n in range(1, 7):
            c.execute("INSERT INTO tables (table_number) VALUES (?)", (n,))

    if c.execute("SELECT COUNT(*) FROM coupons").fetchone()[0] == 0:
        c.execute(
            "INSERT INTO coupons (code, discount_percent) VALUES (?, ?)",
            ("WELCOME10", 10),
        )

    conn.commit()
    conn.close()
