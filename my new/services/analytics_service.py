from __future__ import annotations
import math
from config import DB_PATH, JWT_SECRET
from repositories import catalog_repo, inventory_repo
from services.auth_service import require_authenticated_user

def calculate_reorder_metrics(current_stock: int, min_threshold: int, total_sold_in_window: int, window_days: int, lead_time_days: int, unit_price: float, safety_days: int = 2) -> dict:
    if window_days <= 0:
        raise ValueError('Window days must be positive.')
    if lead_time_days < 1:
        raise ValueError('Lead time must be at least 1 day.')
    avg_daily_demand = total_sold_in_window / float(window_days)
    if total_sold_in_window <= 0:
        reorder_point = int(min_threshold)
    else:
        demand_rop = math.ceil(avg_daily_demand * (lead_time_days + safety_days))
        reorder_point = max(int(min_threshold), demand_rop)
    is_low_stock = current_stock <= min_threshold
    needs_reorder = current_stock <= reorder_point
    runway_days = round(current_stock / avg_daily_demand, 1) if avg_daily_demand > 0 else 'No recent sales'
    target_stock = reorder_point + max(1, math.ceil(avg_daily_demand * 7))
    recommended_order_qty = max(0, target_stock - current_stock) if needs_reorder else 0
    estimated_reorder_cost = round(recommended_order_qty * unit_price * 0.7, 2)
    return {'avg_daily_demand': round(avg_daily_demand, 2), 'reorder_point': reorder_point, 'is_low_stock': is_low_stock, 'needs_reorder': needs_reorder, 'runway_days': runway_days, 'recommended_order_qty': recommended_order_qty, 'estimated_reorder_cost': estimated_reorder_cost}

def get_replenishment_report(token: str, window_days: int = 30, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    target_db = db_path or DB_PATH
    claims = require_authenticated_user(token, secret=secret)
    user_id = int(claims['user_id'])
    products = catalog_repo.list_products(user_id, db_path=target_db)
    sales_map = inventory_repo.get_sales_volume_by_product(user_id, days=window_days, db_path=target_db)
    report = []
    for p in products:
        pid = int(p['id'])
        metrics = calculate_reorder_metrics(int(p['current_stock']), int(p['min_stock_threshold']), sales_map.get(pid, 0), window_days, int(p['lead_time_days']), float(p['unit_price']))
        report.append({'product_id': pid, 'sku': p['sku'], 'name': p['name'], 'category_name': p['category_name'], 'supplier_name': p['supplier_name'], 'current_stock': int(p['current_stock']), 'min_stock_threshold': int(p['min_stock_threshold']), **metrics})
    return report

def get_category_breakdown(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    claims = require_authenticated_user(token, secret=secret)
    products = catalog_repo.list_products(int(claims['user_id']), db_path=db_path or DB_PATH)
    summary = {}
    for p in products:
        cat = str(p['category_name'])
        units = int(p['current_stock'])
        val = units * float(p['unit_price'])
        if cat not in summary:
            summary[cat] = {'category': cat, 'skus': 0, 'total_units': 0, 'retail_value': 0.0}
        summary[cat]['skus'] += 1
        summary[cat]['total_units'] += units
        summary[cat]['retail_value'] = round(summary[cat]['retail_value'] + val, 2)
    return list(summary.values())

def verify_ledger_integrity(token: str, db_path: str | None = None, secret: str | None = None) -> list[dict]:
    target_db = db_path or DB_PATH
    claims = require_authenticated_user(token, secret=secret)
    user_id = int(claims['user_id'])
    products = catalog_repo.list_products(user_id, db_path=target_db)
    movements = inventory_repo.list_movements(user_id, db_path=target_db)
    ledger_sums = {}
    for m in movements:
        pid = int(m['product_id'])
        ledger_sums[pid] = ledger_sums.get(pid, 0) + int(m['quantity_change'])
    return [{'sku': p['sku'], 'name': p['name'], 'current_stock': int(p['current_stock']), 'ledger_sum': ledger_sums.get(int(p['id']), 0), 'status': 'VERIFIED' if int(p['current_stock']) == ledger_sums.get(int(p['id']), 0) else 'MISMATCH'} for p in products]
