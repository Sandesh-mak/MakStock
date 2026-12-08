from __future__ import annotations
import pandas as pd
import streamlit as st
from database.db import init_db
from database.seed_demo import seed_demo_data
from security.auth_security import AuthError
from services import analytics_service, auth_service, catalog_service, inventory_service

st.set_page_config(page_title="MakStock - Smart Inventory & Replenishment", page_icon="📦", layout="wide")
init_db()
seed_demo_data()
def _logout() -> None:
    for k in ["token", "user"]:
        st.session_state.pop(k, None)
    st.rerun()

def render_auth_screen() -> None:
    st.title("📦 MakStock - Smart Inventory & Replenishment System")
    st.caption("Multi-User Inventory Management, Atomic Stock Ledger & Predictive Reorder-Point Engine")
    with st.expander("🔑 Pre-Seeded Demo Accounts", expanded=True):
        c1, c2 = st.columns(2)
        c1.info("Demo User 1 (Electronics): alpha_store / alpha123")
        c2.info("Demo User 2 (Office Supplies): beta_mart / beta123")
    t1_tab, t2_tab = st.tabs(["Login", "Register New Account"])
    with t1_tab:
        with st.form("login_form"):
            ident = st.text_input("Username or Email")
            pwd = st.text_input("Password", type="password")
            if st.form_submit_button("Login", use_container_width=True):
                try:
                    res = auth_service.login_user(ident, pwd)
                    st.session_state["token"] = res["access_token"]
                    st.session_state["user"] = res["user"]
                    st.rerun()
                except (AuthError, ValueError) as exc:
                    st.error(str(exc))
    with t2_tab:
        with st.form("register_form"):
            nu = st.text_input("Username (min 3 chars)")
            ne = st.text_input("Email Address")
            npw = st.text_input("Password (min 6 chars)", type="password")
            if st.form_submit_button("Create Account", use_container_width=True):
                try:
                    auth_service.register_user(nu, ne, npw)
                    st.success("Account created! Switch to Login tab.")
                except ValueError as exc:
                    st.error(str(exc))
def render_dashboard(token: str, user: dict) -> None:
    st.sidebar.title("📦 MakStock")
    st.sidebar.success(f"Logged in as {user["username"]}")
    win = st.sidebar.selectbox("Demand Forecasting Window (Days)", options=[7, 14, 30, 60], index=2)
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        _logout()
    st.sidebar.divider()
    with st.sidebar.expander("⚠️ Danger Zone (Delete Data)"):
        cr = st.checkbox("Confirm clearing all my inventory data", key="cr")
        if st.button("🧹 Clear My Inventory Data", disabled=not cr, use_container_width=True):
            try:
                auth_service.reset_user_inventory_data(token)
                st.success("Inventory data cleared.")
                st.rerun()
            except (AuthError, ValueError) as exc:
                st.error(str(exc))
        st.divider()
        cd = st.checkbox("Confirm permanent account deletion", key="cd")
        if st.button("🗑️ Delete My Account & Data", type="primary", disabled=not cd, use_container_width=True):
            try:
                auth_service.delete_user_account(token)
                _logout()
            except (AuthError, ValueError) as exc:
                st.error(str(exc))
    products = catalog_service.get_products(token)
    categories = catalog_service.get_categories(token)
    suppliers = catalog_service.get_suppliers(token)
    rep = analytics_service.get_replenishment_report(token, window_days=win)
    st.title(f"MakStock Dashboard - {user["username"]}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Products (SKUs)", len(products))
    k2.metric("Total Stock Units", sum(int(p["current_stock"]) for p in products))
    k3.metric("Inventory Retail Value", f"${sum(int(p["current_stock"]) * float(p["unit_price"]) for p in products):,.2f}")
    low_items = [r for r in rep if r["is_low_stock"]]
    need_items = [r for r in rep if r["needs_reorder"]]
    k4.metric("Low-Stock / Reorder Alerts", f"{len(low_items)} / {len(need_items)}")
    if low_items:
        st.warning("Low-Stock Alert: " + ", ".join(f"{i["name"]} ({i["current_stock"]} left)" for i in low_items))
    tabs = st.tabs(["🎯 Smart Reorder & Runway", "📦 Products (CRUD)", "📥 Purchases (Stock-In)", "📤 Sales (Stock-Out)", "🏷️ Categories & Suppliers", "📊 Analytics & Audit"])
    with tabs[0]:
        st.subheader(f"Predictive Replenishment & Runway ({win}-Day Window)")
        if rep:
            df_r = pd.DataFrame(rep)
            cols = ["sku", "name", "category_name", "supplier_name", "current_stock", "min_stock_threshold", "avg_daily_demand", "reorder_point", "runway_days", "recommended_order_qty", "estimated_reorder_cost", "needs_reorder"]
            st.dataframe(df_r[cols], use_container_width=True, hide_index=True)
            to_ord = df_r[df_r["recommended_order_qty"] > 0]
            if not to_ord.empty:
                st.download_button("⬇️ Export Recommended Purchase Order (CSV)", data=to_ord[cols].to_csv(index=False).encode("utf-8"), file_name=f"makstock_reorder_{user["username"]}.csv", mime="text/csv")
        else:
            st.info("No products yet. Add Category, Supplier, and Product first.")
    with tabs[1]:
        st.subheader("Product Catalog")
        if products:
            st.dataframe(pd.DataFrame(products)[["id", "sku", "name", "category_name", "supplier_name", "unit_price", "current_stock", "min_stock_threshold", "lead_time_days"]], use_container_width=True, hide_index=True)
        col_a, col_e = st.columns(2)
        with col_a:
            st.markdown("#### ➕ Add New Product")
            if not categories or not suppliers:
                st.warning("Add at least one Category and Supplier in Tab 5 first.")
            else:
                with st.form("add_prod_form"):
                    cmap = {c["name"]: c["id"] for c in categories}
                    smap = {s["name"]: s["id"] for s in suppliers}
                    sc = st.selectbox("Category", list(cmap.keys()))
                    ss = st.selectbox("Supplier", list(smap.keys()))
                    sku = st.text_input("SKU")
                    pname = st.text_input("Product Name")
                    price = st.number_input("Unit Price ($)", min_value=0.01, value=25.0, step=1.0)
                    stock = st.number_input("Opening Stock", min_value=0, value=10, step=1)
                    thresh = st.number_input("Min Stock Threshold", min_value=0, value=5, step=1)
                    lead = st.number_input("Lead Time (Days)", min_value=1, value=3, step=1)
                    if st.form_submit_button("Create Product", use_container_width=True):
                        try:
                            catalog_service.add_product(token, cmap[sc], smap[ss], sku, pname, float(price), int(stock), int(thresh), int(lead))
                            st.success(f"Product {pname} added!")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
        with col_e:
            st.markdown("#### ✏️ Update or Delete Product")
            if products:
                pmap = {f"{p["sku"]} - {p["name"]}": p for p in products}
                ch = pmap[st.selectbox("Select Product", list(pmap.keys()))]
                with st.form("edit_prod_form"):
                    uname = st.text_input("Name", value=ch["name"])
                    uprice = st.number_input("Unit Price ($)", min_value=0.01, value=float(ch["unit_price"]))
                    uthresh = st.number_input("Min Stock Threshold", min_value=0, value=int(ch["min_stock_threshold"]))
                    ulead = st.number_input("Lead Time (Days)", min_value=1, value=int(ch["lead_time_days"]))
                    b1, b2 = st.columns(2)
                    if b1.form_submit_button("Save Changes", use_container_width=True):
                        try:
                            catalog_service.edit_product(token, int(ch["id"]), uname, float(uprice), int(uthresh), int(ulead))
                            st.success("Product updated.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                    if b2.form_submit_button("🗑️ Delete Product", use_container_width=True):
                        try:
                            catalog_service.remove_product(token, int(ch["id"]))
                            st.success("Product deleted.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
    with tabs[2]:
        st.subheader("Record Supplier Purchase (Atomic Stock-In)")
        if products and suppliers:
            with st.form("purch_form"):
                popts = {f"{p["sku"]} - {p["name"]} (Stock: {p["current_stock"]})": p["id"] for p in products}
                sopts = {s["name"]: s["id"] for s in suppliers}
                sp = st.selectbox("Product", list(popts.keys()))
                ssup = st.selectbox("Supplier", list(sopts.keys()))
                qty = st.number_input("Quantity Purchased", min_value=1, value=10, step=1)
                cost = st.number_input("Unit Purchase Cost ($)", min_value=0.01, value=15.0, step=1.0)
                ref = st.text_input("Reference / PO # (optional)")
                if st.form_submit_button("Record Purchase & Increase Stock", use_container_width=True):
                    try:
                        res = inventory_service.process_purchase(token, int(popts[sp]), int(sopts[ssup]), int(qty), float(cost), ref)
                        st.success(f"Purchase recorded! New stock: {res["new_stock"]}")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
        purchs = inventory_service.get_purchases(token)
        if purchs:
            st.dataframe(pd.DataFrame(purchs), use_container_width=True, hide_index=True)
    with tabs[3]:
        st.subheader("Record Customer Sale (Atomic Stock-Out)")
        if products:
            with st.form("sale_form"):
                popts = {f"{p["sku"]} - {p["name"]} (Available: {p["current_stock"]})": p["id"] for p in products}
                sp = st.selectbox("Product to Sell", list(popts.keys()))
                qty = st.number_input("Quantity Sold", min_value=1, value=1, step=1)
                ref = st.text_input("Order / Invoice # (optional)")
                if st.form_submit_button("Complete Sale & Deduct Stock", use_container_width=True):
                    try:
                        res = inventory_service.process_sale(token, int(popts[sp]), int(qty), ref)
                        st.success(f"Sale completed (${res["total_amount"]:,.2f})! Remaining: {res["new_stock"]}")
                        st.rerun()
                    except ValueError as exc:
                        st.error(f"Transaction Rolled Back: {exc}")
        slist = inventory_service.get_sales(token)
        if slist:
            st.dataframe(pd.DataFrame(slist), use_container_width=True, hide_index=True)
    with tabs[4]:
        cl, cr = st.columns(2)
        with cl:
            st.subheader("Categories")
            with st.form("cat_form"):
                cname = st.text_input("Category Name")
                cdesc = st.text_input("Description (optional)")
                if st.form_submit_button("Add Category", use_container_width=True):
                    try:
                        catalog_service.add_category(token, cname, cdesc)
                        st.success("Category added.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
            if categories:
                st.dataframe(pd.DataFrame(categories)[["id", "name", "description"]], use_container_width=True, hide_index=True)
        with cr:
            st.subheader("Suppliers")
            with st.form("sup_form"):
                sname = st.text_input("Supplier Name")
                semail = st.text_input("Contact Email")
                sphone = st.text_input("Phone")
                if st.form_submit_button("Add Supplier", use_container_width=True):
                    try:
                        catalog_service.add_supplier(token, sname, semail, sphone)
                        st.success("Supplier added.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
            if suppliers:
                st.dataframe(pd.DataFrame(suppliers)[["id", "name", "contact_email", "phone"]], use_container_width=True, hide_index=True)
    with tabs[5]:
        st.subheader("Inventory Analytics & Immutable Audit Ledger")
        csum = analytics_service.get_category_breakdown(token)
        if csum:
            st.markdown("#### Stock Value by Category")
            st.bar_chart(pd.DataFrame(csum).set_index("category")["retail_value"])
        st.markdown("#### Database Ledger Reconciliation Check")
        audit = analytics_service.verify_ledger_integrity(token)
        if audit:
            st.dataframe(pd.DataFrame(audit), use_container_width=True, hide_index=True)
        movs = inventory_service.get_movements(token)
        if movs:
            st.markdown("#### Immutable Stock Movement History")
            st.dataframe(pd.DataFrame(movs), use_container_width=True, hide_index=True)
def main() -> None:
    tok = st.session_state.get("token")
    usr = st.session_state.get("user")
    if not tok or not usr:
        render_auth_screen()
        return
    try:
        auth_service.require_authenticated_user(tok)
        render_dashboard(tok, usr)
    except AuthError as exc:
        st.error(f"Session invalid or expired: {exc}")
        _logout()
if __name__ == "__main__":
    main()



