from __future__ import annotations
from config import DB_PATH, JWT_SECRET
from repositories import inventory_repo
from services.auth_service import require_authenticated_user

def process_purchase(token: str, product_id: int, supplier_id: int, quantity: int, unit_cost: float, reference_no: str = '', db_path: str | None = None, secret: str | None = None) -> dict:
    claims = require_authenticated_user(token, secret=secret)
    if quantity <= 0:
        raise ValueError('Purchase quantity must be greater than zero.')
    if unit_cost <= 0:
        raise ValueError('Unit purchase cost must be greater than zero.')
    return inventory_repo.record_purchase(int(claims['user_id']), int(product_id), int(supplier_id), int(quantity), float(unit_cost), reference_no.strip(), db_path=db_path or DB_PATH)

def process_sale(token: str, product_id: int, quantity: int, reference_no: str = '', db_path: str | None = None, secret: str | None = None) -> dict:
    claims = require_authenticated_user(token, secret=secret)
    if quantity <= 0:
        raise ValueError('Sale quantity must be greater than zero.')
    return inventory_repo.record_sale(int(claims['user_id']), int(product_id), int(quantity), reference_no.strip(), db_path=db_path or DB_PATH)

def get_purchases(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    claims = require_authenticated_user(token, secret=secret)
    return inventory_repo.list_purchases(int(claims['user_id']), db_path=db_path or DB_PATH)

def get_sales(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    claims = require_authenticated_user(token, secret=secret)
    return inventory_repo.list_sales(int(claims['user_id']), db_path=db_path or DB_PATH)

def get_movements(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    claims = require_authenticated_user(token, secret=secret)
    return inventory_repo.list_movements(int(claims['user_id']), db_path=db_path or DB_PATH)
