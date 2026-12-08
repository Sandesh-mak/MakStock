from __future__ import annotations
from database.db import get_connection, transaction

def list_categories(user_id: int, db_path: str | None = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM categories WHERE user_id = ? ORDER BY name", (user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def create_category(user_id: int, name: str, description: str = "", db_path: str | None = None) -> int:
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO categories (user_id, name, description) VALUES (?, ?, ?)",
            (user_id, name, description),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

def list_suppliers(user_id: int, db_path: str | None = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM suppliers WHERE user_id = ? ORDER BY name", (user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def create_supplier(user_id: int, name: str, contact_email: str = "", phone: str = "", db_path: str | None = None) -> int:
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO suppliers (user_id, name, contact_email, phone) VALUES (?, ?, ?, ?)",
            (user_id, name, contact_email, phone),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

def list_products(user_id: int, db_path: str | None = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT p.*, c.name AS category_name, s.name AS supplier_name
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN suppliers s ON p.supplier_id = s.id
            WHERE p.user_id = ?
            ORDER BY p.id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def create_product(
    user_id: int,
    category_id: int,
    supplier_id: int,
    sku: str,
    name: str,
    unit_price: float,
    opening_stock: int,
    min_stock_threshold: int,
    lead_time_days: int,
    db_path: str | None = None,
) -> int:
    with transaction(db_path) as conn:
        cat = conn.execute("SELECT id FROM categories WHERE id = ? AND user_id = ?", (category_id, user_id)).fetchone()
        sup = conn.execute("SELECT id FROM suppliers WHERE id = ? AND user_id = ?", (supplier_id, user_id)).fetchone()
        if not cat or not sup:
            raise ValueError("Invalid category or supplier reference for this user.")

        cur = conn.execute(
            """
            INSERT iNTO products (user_id, category_id, supplier_id, sku, name, unit_price, current_stock, min_stock_threshold, lead_time_days)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, category_id, supplier_id, sku, name, unit_price, opening_stock, min_stock_threshold, lead_time_days),
        )
        product_id = int(cur.lastrowid)
        if opening_stock > 0:
            conn.execute(
                """
                INSERT iNTO stock_movements (user_id, product_id, movement_type, quantity_change, reference)
                VALUES (?, ?, 'OPENING', ?, 'Initial Opening Stock')
                """,
                (user_id, product_id, opening_stock),
            )
        return product_id

def update_product(
    user_id: int,
    product_id: int,
    name: str,
    unit_price: float,
    min_stock_threshold: int,
    lead_time_days: int,
    db_path: str | None = None,
) -> bool:
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            """
            UPDATE products
            SET name = ?, unit_price = ?, min_stock_threshold = ?, lead_time_days = ?
            WHERE id = ? AND user_id = ?
            """,
            (name, unit_price, min_stock_threshold, lead_time_days, product_id, user_id),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()

def delete_product(user_id: int, product_id: int, db_path: str | None = None) -> bool:
    conn = get_connection(db_path)
    try:
        cur = conn.execute("DELETE FROM products WHERE id = ? AND user_id = ?", (product_id, user_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


