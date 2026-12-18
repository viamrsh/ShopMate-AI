import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(os.getenv("DATABASE_PATH", Path(__file__).with_name("shopmate.db")))
if not DB_PATH.is_absolute():
    DB_PATH = Path(__file__).parent / DB_PATH

@contextmanager
def connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with connection() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT DEFAULT '',
            unit TEXT NOT NULL DEFAULT 'piece',
            price REAL NOT NULL DEFAULT 0,
            stock REAL NOT NULL DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1
        )""")
        conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            notes TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'REQUESTED',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        count = conn.execute("SELECT COUNT(*) AS n FROM products").fetchone()["n"]
        if count == 0:
            demo = [
                ("2.5 mm copper wire", "Demo electrical copper wire", "metre", 18.0, 500),
                ("1.5 mm copper wire", "Demo electrical copper wire", "metre", 12.0, 350),
                ("PVC insulation tape", "Demo insulation tape", "roll", 25.0, 80),
                ("LED bulb 9W", "Demo LED bulb", "piece", 75.0, 45),
                ("Electrical switch 6A", "Demo modular switch", "piece", 35.0, 60),
            ]
            conn.executemany(
                "INSERT INTO products(name, description, unit, price, stock) VALUES(?,?,?,?,?)",
                demo
            )

def list_products(search: str = ""):
    with connection() as conn:
        if search.strip():
            rows = conn.execute(
                """SELECT id,name,description,unit,price,stock FROM products
                   WHERE active=1 AND (name LIKE ? OR description LIKE ?) ORDER BY name""",
                (f"%{search}%", f"%{search}%")
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id,name,description,unit,price,stock FROM products WHERE active=1 ORDER BY name"
            ).fetchall()
        return [dict(r) for r in rows]

def create_order(product_name, quantity, unit, customer_name, phone, notes=""):
    with connection() as conn:
        product = conn.execute(
            "SELECT name,unit,stock FROM products WHERE active=1 AND name=? COLLATE NOCASE",
            (product_name,)
        ).fetchone()
        if not product:
            raise ValueError("That exact product is not in the active catalogue.")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if quantity > product["stock"]:
            raise ValueError(f"Only {product['stock']} {product['unit']} are currently shown in demo stock.")
        cur = conn.execute(
            """INSERT INTO orders(product_name,quantity,unit,customer_name,phone,notes)
               VALUES(?,?,?,?,?,?)""",
            (product["name"], quantity, product["unit"], customer_name, phone, notes)
        )
        return cur.lastrowid

def list_orders():
    with connection() as conn:
        rows = conn.execute(
            "SELECT id,product_name,quantity,unit,customer_name,phone,notes,status,created_at FROM orders ORDER BY id DESC"
        ).fetchall()
        return [dict(r) for r in rows]
