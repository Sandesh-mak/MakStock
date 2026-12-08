from __future__ import annotations
import sqlite3
from config import DB_PATH, JWT_SECRET
from repositories import catalog_repo
from services.auth_service import require_authenticated_user

def get_categories(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    claims = require_authenticated_user(token, secret=secret)
    return catalog_repo.list_categories(int(claims['user_id']), db_path=db_path or DB_PATH)

def add_category(token: str, name: str, description: str = '', db_path: str | None = None, secret: str | None = None) -> int:
    claims = require_authenticated_user(token, secret=secret)
    clean_name = name.strip()
    if not clean_name:
        raise ValueError('Category name cannot be empty.')
    try:
        return catalog_repo.create_category(int(claims['user_id']), clean_name, description.strip(), db_path=db_path or DB_PATH)
    except sqlite3.IntegrityError as exc:
        raise ValueError(f'Category {clean_name} already exists.') from exc

def get_suppliers(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    claims = require_authenticated_user(token, secret=secret)
    return catalog_repo.list_suppliers(int(claims['user_id']), db_path=db_path or DB_PATH)

def add_supplier(token: str, name: str, contact_email: str = '', phone: str = '', db_path: str | None = None, secret: str | None = None) -> int:
    claims = require_authenticated_user(token, secret=secret)
    clean_name = name.strip()
    if not clean_name:
        raise ValueError('Supplier name cannot be empty.')
    try:
        return catalog_repo.create_supplier(int(claims['user_id']), clean_name, contact_email.strip(), phone.strip(), db_path=db_path or DB_PATH)
    except sqlite3.IntegrityError as exc:
        raise ValueError(f'Supplier {clean_name} already exists.') from exc

def get_products(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    claims = require_authenticated_user(token, secret=secret)
    return catalog_repo.list_products(int(claims['user_id']), db_path=db_path or DB_PATH)

def add_product(token: str, category_id: int, supplier_id: int, sku: str, name: str, unit_price: float, opening_stock: int, min_stock_threshold: int, lead_time_days: int = 3, db_path: str | None = None, secret: str | None = None) -> int:
    claims = require_authenticated_user(token, secret=secret)
    clean_sku = sku.strip().upper()
    clean_name = name.strip()
    if not clean_sku or not clean_name:
        raise ValueError('SKU and product name are required.')
    if unit_price <= 0:
        raise ValueError('Unit price must be greater than zero.')
    if opening_stock < 0 or min_stock_threshold < 0:
        raise ValueError('Stock quantities cannot be negative.')
    if lead_time_days < 1:
        raise ValueError('Lead time must be at least 1 day.')
    try:
        return catalog_repo.create_product(int(claims['user_id']), int(category_id), int(supplier_id), clean_sku, clean_name, float(unit_price), int(opening_stock), int(min_stock_threshold), int(lead_time_days), db_path=db_path or DB_PATH)
    except sqlite3.IntegrityError as exc:
        raise ValueError(f'SKU {clean_sku} already exists in your catalog.') from exc

def edit_product(token: str, product_id: int, name: str, unit_price: float, min_stock_threshold: int, lead_time_days: int, db_path: str | None = None, secret: str | None = None) -> bool:
    claims = require_authenticated_user(token, secret=secret)
    clean_name = name.strip()
    if not clean_name:
        raise ValueError('Product name cannot be empty.')
    if unit_price <= 0:
        raise ValueError('Unit price must be greater than zero.')
    if min_stock_threshold < 0 or lead_time_days < 1:
        raise ValueError('Invalid threshold or lead time value.')
    updated = catalog_repo.update_product(int(claims['user_id']), int(product_id), clean_name, float(unit_price), int(min_stock_threshold), int(lead_time_days), db_path=db_path or DB_PATH)
    if not updated:
        raise ValueError('Product not found or access denied.')
    return True

def remove_product(token: str, product_id: int, db_path: str | None = None, secret: str | None = None) -> bool:
    claims = require_authenticated_user(token, secret=secret)
    deleted = catalog_repo.delete_product(int(claims['user_id']), int(product_id), db_path=db_path or DB_PATH)
    if not deleted:
        raise ValueError('Product not found or access denied.')
    return True
