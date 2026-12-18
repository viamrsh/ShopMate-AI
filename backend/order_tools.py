
import sqlite3
import math
import re
import secrets
import json

from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime


# ==========================================
# 1. DATABASE CONFIGURATION
# ==========================================

DB_PATH = Path(__file__).resolve().parent / "shopmate.db"


def get_connection():

    conn = sqlite3.connect(
        DB_PATH,
        timeout=10
    )

    conn.row_factory = sqlite3.Row

    return conn


# ==========================================
# 2. INITIALIZE ORDER DATABASE
# ==========================================

def initialize_order_database():

    with get_connection() as conn:

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(orders)"
            )
        }

        new_columns = {
            "unit_price": "REAL",
            "total_amount": "REAL",
            "confirmation_id": "TEXT"
        }

        for name, datatype in new_columns.items():

            if name not in columns:

                conn.execute(
                    f"ALTER TABLE orders "
                    f"ADD COLUMN {name} {datatype}"
                )

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_order_confirmation
            ON orders(confirmation_id)
        """)

    print("[DATABASE] Order database ready.")


# ==========================================
# 3. VALIDATE CUSTOMER DETAILS
# ==========================================

def validate_customer(customer_name, phone):

    name = str(customer_name).strip()

    phone = re.sub(
        r"[\s()+-]",
        "",
        str(phone)
    )

    if phone.startswith("91") and len(phone) == 12:

        phone = phone[2:]

    if len(name) < 2 or len(name) > 100:

        return {
            "success": False,
            "error": "Please provide a valid customer name."
        }

    if not re.fullmatch(r"[6-9][0-9]{9}", phone):

        return {
            "success": False,
            "error": "Please provide a valid Indian mobile number."
        }

    return {
        "success": True,
        "customer_name": name,
        "phone": phone
    }


# ==========================================
# 4. CALCULATE ORDER TOTAL
# ==========================================

def calculate_amount(price, quantity):

    total = (
        Decimal(str(price)) *
        Decimal(str(quantity))
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return float(total)


# ==========================================
# 5. PREPARE ORDER QUOTATION
# ==========================================

def prepare_order(
    product_name,
    quantity,
    customer_name,
    phone
):

    try:

        quantity = float(quantity)

        if not math.isfinite(quantity) or quantity <= 0:

            raise ValueError()

    except (ValueError, TypeError, OverflowError):

        return {
            "success": False,
            "error": "Quantity must be a positive number."
        }

    customer = validate_customer(
        customer_name,
        phone
    )

    if not customer["success"]:

        return customer

    with get_connection() as conn:

        product = conn.execute("""
            SELECT id, name, unit, price, stock
            FROM products
            WHERE LOWER(name) = LOWER(?)
            AND active = 1
        """, (product_name.strip(),)).fetchone()

    if product is None:

        return {
            "success": False,
            "error": "Product not found. Select an exact product."
        }

    if product["unit"] in ("piece", "roll"):

        if not quantity.is_integer():

            return {
                "success": False,
                "error": "This product requires a whole-number quantity."
            }

    if quantity > product["stock"]:

        return {
            "success": False,
            "error": "Insufficient stock.",
            "available_stock": product["stock"],
            "unit": product["unit"]
        }

    total = calculate_amount(
        product["price"],
        quantity
    )

    return {
        "success": True,
        "status": "AWAITING_CONFIRMATION",
        "confirmation_id": secrets.token_hex(16),
        "product_id": product["id"],
        "product_name": product["name"],
        "quantity": quantity,
        "unit": product["unit"],
        "unit_price": product["price"],
        "total_amount": total,
        "currency": "INR",
        "customer_name": customer["customer_name"],
        "phone": customer["phone"]
    }


# ==========================================
# 6. FORMAT ORDER CONFIRMATION
# ==========================================

def order_summary(order):

    quantity = f"{order['quantity']:g}"

    unit = order["unit"]

    if order["quantity"] != 1:

        unit += "s"

    return (
        f"{order['customer_name']}, your order is "
        f"{quantity} {unit} of "
        f"{order['product_name']}, "
        f"for {order['total_amount']:.2f} rupees. "
        f"Your mobile number ends in "
        f"{order['phone'][-4:]}. "
        "Say confirm order to place the order, "
        "or cancel order to cancel."
    )


# ==========================================
# 7. SAVE CONFIRMED ORDER
# ==========================================

def save_confirmed_order(order):

    if order.get("status") != "AWAITING_CONFIRMATION":

        return {
            "success": False,
            "error": "No pending order."
        }

    conn = get_connection()

    try:

        # Prevent simultaneous orders from
        # modifying the same inventory.
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute("""
            SELECT id, total_amount
            FROM orders
            WHERE confirmation_id = ?
        """, (
            order["confirmation_id"],
        )).fetchone()

        if existing:

            conn.rollback()

            return {
                "success": True,
                "order_id": existing["id"],
                "total_amount": existing["total_amount"],
                "status": "CONFIRMED"
            }

        product = conn.execute("""
            SELECT id, name, unit, price, stock
            FROM products
            WHERE id = ?
            AND active = 1
        """, (
            order["product_id"],
        )).fetchone()

        if product is None:

            raise ValueError(
                "The product is no longer available."
            )

        if product["stock"] < order["quantity"]:

            raise ValueError(
                "Stock has changed. Please prepare a new order."
            )

        if product["price"] != order["unit_price"]:

            raise ValueError(
                "Price has changed. Please prepare a new order."
            )

        if (
            product["name"] != order["product_name"]
            or product["unit"] != order["unit"]
        ):

            raise ValueError(
                "Product details have changed."
            )

        # Reserve the ordered quantity
        updated = conn.execute("""
            UPDATE products
            SET stock = stock - ?
            WHERE id = ?
            AND stock >= ?
        """, (
            order["quantity"],
            product["id"],
            order["quantity"]
        ))

        if updated.rowcount != 1:

            raise ValueError("Unable to reserve stock.")

        # Insert confirmed order
        cursor = conn.execute("""
            INSERT INTO orders (
                product_name,
                quantity,
                unit,
                customer_name,
                phone,
                notes,
                status,
                unit_price,
                total_amount,
                confirmation_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            product["name"],
            order["quantity"],
            product["unit"],
            order["customer_name"],
            order["phone"],
            "Created by ShopMate AI",
            "CONFIRMED",
            order["unit_price"],
            order["total_amount"],
            order["confirmation_id"]
        ))

        order_id = cursor.lastrowid

        conn.commit()

        return {
            "success": True,
            "order_id": order_id,
            "product_name": product["name"],
            "quantity": order["quantity"],
            "unit": product["unit"],
            "total_amount": order["total_amount"],
            "currency": "INR",
            "status": "CONFIRMED"
        }

    except Exception as error:

        conn.rollback()

        return {
            "success": False,
            "error": str(error)
        }

    finally:

        conn.close()


# ==========================================
# 8. LIST SAVED ORDERS
# ==========================================

def list_saved_orders():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                id,
                product_name,
                quantity,
                unit,
                unit_price,
                total_amount,
                status,
                created_at
            FROM orders
            ORDER BY id DESC
        """).fetchall()

    return [
        dict(row)
        for row in rows
    ]


# ==========================================
# 9. TEST ORDER MANAGEMENT
# ==========================================

if __name__ == "__main__":

    initialize_order_database()

    print("\n" + "=" * 50)
    print("SHOPMATE ORDER MANAGEMENT TEST")
    print("=" * 50)

    order = prepare_order(
        product_name="2.5 mm copper wire",
        quantity=10,
        customer_name="Demo Customer",
        phone="9999999999"
    )

    if order["success"]:

        print("\nORDER SUMMARY:")

        print(order_summary(order))

        confirmation = input(
            "\nType 'confirm order' to save "
            "this test order: "
        ).lower().strip()

        if confirmation == "confirm order":

            result = save_confirmed_order(order)

            print("\nORDER RESULT:")

            print(json.dumps(
                result,
                indent=4
            ))

        else:

            print("\nOrder cancelled.")

    else:

        print(order["error"])

    print("\nSAVED ORDERS:")

    print(json.dumps(
        list_saved_orders(),
        indent=4
    ))
