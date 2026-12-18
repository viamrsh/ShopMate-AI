
import sqlite3
import math
import json

from pathlib import Path
from decimal import Decimal

# =====================================
# DATABASE CONFIGURATION
# =====================================

DB_PATH = Path(__file__).resolve().parent / "shopmate.db"


def get_connection():

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    return conn


# =====================================
# TOOL 1: LIST PRODUCTS
# =====================================

def list_products():

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT id, name, description,
                   unit, price, stock
            FROM products
            WHERE active = 1
            ORDER BY name
            """
        ).fetchall()

    return [dict(row) for row in rows]


# =====================================
# TOOL 2: SEARCH PRODUCTS
# =====================================

def search_products(query):

    query = str(query).strip()

    if not query:
        return []

    keyword = f"%{query}%"

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT id, name, description,
                   unit, price, stock
            FROM products
            WHERE active = 1
            AND (
                name LIKE ?
                OR description LIKE ?
            )
            ORDER BY name
            """,
            (keyword, keyword)
        ).fetchall()

    return [dict(row) for row in rows]


# =====================================
# TOOL 3: GET PRODUCT DETAILS
# =====================================

def get_product(product_name):

    with get_connection() as conn:

        row = conn.execute(
            """
            SELECT id, name, description,
                   unit, price, stock
            FROM products
            WHERE active = 1
            AND name = ? COLLATE NOCASE
            """,
            (product_name.strip(),)
        ).fetchone()

    if row is None:

        return {
            "success": False,
            "message": "Product not found."
        }

    return {
        "success": True,
        "product": dict(row)
    }


# =====================================
# TOOL 4: CHECK STOCK
# =====================================

def check_stock(product_name, quantity):

    try:
        quantity = float(quantity)
    except (ValueError, TypeError):
        return {
            "success": False,
            "message": "Invalid quantity."
        }

    if not math.isfinite(quantity) or quantity <= 0:

        return {
            "success": False,
            "message": "Quantity must be greater than zero."
        }

    result = get_product(product_name)

    if not result["success"]:
        return result

    product = result["product"]

    return {
        "success": True,
        "product_name": product["name"],
        "requested_quantity": quantity,
        "available_stock": product["stock"],
        "unit": product["unit"],
        "in_stock": product["stock"] >= quantity
    }


# =====================================
# TOOL 5: GET PRICE
# =====================================

def get_price(product_name):

    result = get_product(product_name)

    if not result["success"]:
        return result

    product = result["product"]

    return {
        "success": True,
        "product_name": product["name"],
        "price": product["price"],
        "unit": product["unit"],
        "currency": "INR"
    }


# =====================================
# TOOL 6: CALCULATE ORDER TOTAL
# =====================================

def calculate_total(product_name, quantity):

    stock_result = check_stock(
        product_name,
        quantity
    )

    if not stock_result["success"]:
        return stock_result

    if not stock_result["in_stock"]:

        return {
            "success": False,
            "message": "Insufficient stock.",
            "available_stock": stock_result["available_stock"]
        }

    price_result = get_price(product_name)

    if not price_result["success"]:
        return price_result

    quantity = stock_result["requested_quantity"]

    total = (
        Decimal(str(price_result["price"]))
        * Decimal(str(quantity))
    )

    return {
        "success": True,
        "product_name": price_result["product_name"],
        "quantity": quantity,
        "unit": price_result["unit"],
        "unit_price": price_result["price"],
        "total_amount": float(
            total.quantize(Decimal("0.01"))
        ),
        "currency": "INR"
    }


# =====================================
# TEST ALL INVENTORY TOOLS
# =====================================

if __name__ == "__main__":

    print("\nSHOPMATE INVENTORY TOOL TEST")
    print("=" * 45)

    products = list_products()

    print("\nAVAILABLE PRODUCTS:")

    for product in products:

        print(
            f"{product['name']} | "
            f"Rs. {product['price']} | "
            f"Stock: {product['stock']} "
            f"{product['unit']}"
        )

    if products:

        product_name = products[0]["name"]

        tests = [
            (
                "SEARCH PRODUCT",
                search_products(product_name)
            ),
            (
                "PRODUCT DETAILS",
                get_product(product_name)
            ),
            (
                "CHECK STOCK",
                check_stock(product_name, 5)
            ),
            (
                "GET PRICE",
                get_price(product_name)
            ),
            (
                "CALCULATE TOTAL",
                calculate_total(product_name, 5)
            )
        ]

        for title, result in tests:

            print(f"\n{title}:")

            print(
                json.dumps(
                    result,
                    indent=4,
                    ensure_ascii=False
                )
            )

    else:

        print("No active products found.")

    print("\nInventory tool test completed.")
