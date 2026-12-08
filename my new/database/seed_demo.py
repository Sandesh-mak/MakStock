from __future__ import annotations
from repositories import user_repo
from services import auth_service, catalog_service, inventory_service

def seed_demo_data(db_path: str | None = None) -> None:
    if user_repo.get_user_by_username('alpha_store', db_path=db_path):
        return
    auth_service.register_user('alpha_store', 'alpha@makstock.demo', 'alpha123', db_path=db_path)
    t1 = auth_service.login_user('alpha_store', 'alpha123', db_path=db_path)['access_token']
    c_audio = catalog_service.add_category(t1, 'Audio & Wearables', 'Headphones and smartwatches', db_path=db_path)
    c_comp = catalog_service.add_category(t1, 'Computing Peripherals', 'Keyboards, mice, hubs', db_path=db_path)
    s_tech = catalog_service.add_supplier(t1, 'ApexTech Distributors', 'orders@apextech.demo', '+1-555-0101', db_path=db_path)
    s_nova = catalog_service.add_supplier(t1, 'NovaGadget Wholesale', 'sales@novagadget.demo', '+1-555-0102', db_path=db_path)
    p1 = catalog_service.add_product(t1, c_audio, s_tech, 'EL-101', 'Noise-Cancelling Headphones', 120.0, 25, 8, 4, db_path=db_path)
    p2 = catalog_service.add_product(t1, c_comp, s_nova, 'EL-102', 'Mechanical RGB Keyboard', 85.0, 12, 10, 3, db_path=db_path)
    p3 = catalog_service.add_product(t1, c_comp, s_tech, 'EL-103', 'USB-C 8-in-1 Docking Hub', 45.0, 6, 8, 5, db_path=db_path)
    inventory_service.process_purchase(t1, p1, s_tech, 10, 75.0, 'PO-A001', db_path=db_path)
    inventory_service.process_sale(t1, p1, 18, 'SO-A101', db_path=db_path)
    inventory_service.process_sale(t1, p2, 6, 'SO-A102', db_path=db_path)
    inventory_service.process_sale(t1, p3, 2, 'SO-A103', db_path=db_path)
    auth_service.register_user('beta_mart', 'beta@makstock.demo', 'beta123', db_path=db_path)
    t2 = auth_service.login_user('beta_mart', 'beta123', db_path=db_path)['access_token']
    c_paper = catalog_service.add_category(t2, 'Paper & Stationery', 'Copy paper, notebooks, pens', db_path=db_path)
    s_office = catalog_service.add_supplier(t2, 'Metro Office Supply', 'supply@metrooffice.demo', '+1-555-0201', db_path=db_path)
    b1 = catalog_service.add_product(t2, c_paper, s_office, 'OF-201', 'A4 Copier Paper Box (5 Reams)', 32.0, 40, 15, 2, db_path=db_path)
    b2 = catalog_service.add_product(t2, c_paper, s_office, 'OF-202', 'Gel Ink Pen Pack (12 pcs)', 12.0, 9, 10, 2, db_path=db_path)
    inventory_service.process_purchase(t2, b1, s_office, 15, 20.0, 'PO-B001', db_path=db_path)
    inventory_service.process_sale(t2, b1, 22, 'SO-B201', db_path=db_path)
    inventory_service.process_sale(t2, b2, 3, 'SO-B202', db_path=db_path)
