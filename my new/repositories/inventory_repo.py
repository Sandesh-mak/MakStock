from __future__ import annotations

from database.db import get_connection, transaction


def record_purchase(
    user_id: int,
    product_id: int,
    supplier_id: int,
    quantity: int,
    unit_cost: float,
    reference_no: str = "",
    db_path: str | None = None,
) -> dict:
    with transaction(db_path) as conn:
        prod = conn.execute(
            "SELECT id, current_stock FROM products WHERE id = ? AND user_id = ?",
            (product_id, user_id),
        ).fetchone()
        if not prod:
            raise ValueError("Product not found or access denied.")
        sup = conn.execute(
            "SELECT id FROM suppliers WHERE id = ? AND user_id = ?",
            (supplier_id, user_id),
        ).fetchone()
        if not sup:
            raise ValueError("Supplier not found or access denied.")

        cur = conn.execute(
            """
            INSERT INTO purchases (user_id, product_id, supplier_id, quantity, unit_cost, reference_no)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, product_id, supplier_id, quantity, unit_cost, reference_no),
        )
        purchase_id = int(cur.lastrowid)
        new_stock = int(prod["current_stock"]) + quantity
        conn.execute(
            "UPDATE products SET current_stock = ? WHERE id = ? AND user_id = ?",
            (new_stock, product_id, user_id),
        )
        conn.execute(
            """
            INSERT INTO stock_movements (user_id, product_id, movement_type, quantity_change, reference)
            VALUES (?, ?, 'PURCHASE', ?, ?)
            """,
            (user_id, product_id, quantity, reference_no or f"PO-{purchase_id}"),
        )
        return {"purchase_id": purchase_id, "new_stock": new_stock}


def record_sale(
    user_id: int,
    product_id: int,
    quantity: int,
    reference_no: str = "",
    db_path: str | None = None,
) -> dict:
    with transaction(db_path) as conn:
        prod = conn.execute(
            "SELECT id, current_stock, unit_price FROM products WHERE id = ? AND user_id = ?",
            (product_id, user_id),
        ).fetchone()
        if not prod:
            raise ValueError("Product not found or access denied.")
        available = int(prod["current_stock"])
        if quantity > available:
            raise ValueError(
                f"Insufficient stock: requested {quantity}, available {available}."
            )

        unit_price = float(prod["unit_price"])
        cur = conn.execute(
            """
            INSERT INTO sales (user_id, product_id, quantity, unit_price, reference_no)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, product_id, quantity, unit_price, reference_no),
        )
        sale_id = int(cur.lastrowid)
        new_stock = available - quantity
        conn.execute(
            "UPDATE products SET current_stock = ? WHERE id = ? AND user_id = ?",
            (new_stock, product_id, user_id),
        )
        conn.execute(
            """
            INSERT INTO stock_movements (user_id, product_id, movement_type, quantity_change, reference)
            VALUES (?, ?, 'SALE', ?, ?)
            """,
            (user_id, product_id, -quantity, reference_no or f"SO-{sale_id}"),
        )
        return {
            "sale_id": sale_id,
            "new_stock": new_stock,
            "total_amount": round(quantity * unit_price, 2),
        }


def list_purchases(user_id: int, db_path: str | None = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT pu.id, p.sku, p.name AS product_name, s.name AS supplier_name,
                   pu.quantity, pu.unit_cost, ROUND(pu.quantity * pu.unit_cost, 2) AS total_cost,
                   pu.reference_no, pu.purchased_at
            FROM purchases pu
            JOIN products p ON pu.product_id = p.id
            JOIN suppliers s ON pu.supplier_id = s.id
            WHERE pu.user_id = ?
            ORDER BY pu.id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_sales(user_id: int, db_path: str | None = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT sa.id, p.sku, p.name AS product_name, sa.quantity, sa.unit_price,
                   ROUND(sa.quantity * sa.unit_price, 2) AS total_revenue,
                   sa.reference_no, sa.sold_at
            FROM sales sa
            JOIN products p ON sa.product_id = p.id
            WHERE sa.user_id = ?
            ORDER BY sa.id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_movements(user_id: int, db_path: str | None = None) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT sm.id, sm.product_id, p.sku, p.name AS product_name, sm.movement_type,
                   sm.quantity_change, sm.reference, sm.created_at
            FROM stock_movements sm
            JOIN products p ON sm.product_id = p.id
            WHERE sm.user_id = ?
            ORDER BY sm.id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_sales_volume_by_product(
    user_id: int,
    days: int = 30,
    db_path: str | None = None,
) -> dict[int, int]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT product_id, COALESCE(SUM(quantity), 0) AS total_sold
            FROM sales
            WHERE user_id = ? AND datetime(sold_at) >= datetime('now', ?)
            GROUP BY product_id
            """,
            (user_id, f"-{int(days)} days"),
        ).fetchall()
        return {int(r["product_id"]): int(r["total_sold"]) for r in rows}
    finally:
        conn.close()