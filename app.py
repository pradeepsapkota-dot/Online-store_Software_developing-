# Online store admin app
# run with: python -m streamlit run app.py

import logging
import os

import mysql.connector
import streamlit as st

from auth import check_login
from order_operations import (
    DELETABLE_STATUSES,
    create_order,
    delete_order,
    get_all_customers,
    get_all_orders,
    get_order_details,
    get_order_items,
    get_payment_details,
    next_status,
    record_payment,
    update_order_status,
)
from pin_security import change_pin, is_pin_configured, set_initial_pin, verify_pin
from product_operations import (
    add_products,
    delete_product,
    get_all_products,
    get_categories,
    get_product_by_id,
    search_products,
    update_product,
)
from stock_operations import increase_product_stock
from validation import PAYMENT_METHODS

LOW_STOCK_LIMIT = 8
NEW_CATEGORY = "+ New category"

# database errors get printed in the terminal
logging.basicConfig(level=logging.INFO)

st.set_page_config(page_title="Online Store Management", page_icon="🛒", layout="wide")


# ---------- helpers ----------

def safe_call(action, function, *inputs):
    # runs a database function and shows the error if something goes wrong
    # usage: ok, products = safe_call("load products", get_all_products)
    try:
        result = function(*inputs)
        return True, result

    except ValueError as error:
        # our own messages from validation.py
        st.error(str(error))

    except mysql.connector.Error:
        # real database error, don't show the details to the user
        logging.exception("Database error while trying to %s", action)
        st.error(f"Could not {action}. Please try again later.")

    return False, None


def reload_with_message(message):
    st.session_state.message = message
    st.rerun()


def show_saved_message():
    if "message" in st.session_state:
        st.success(st.session_state.message)
        del st.session_state.message


def money(value):
    return f"€{float(value):.2f}"


def choose_category(selected, typed, categories):
    if selected != NEW_CATEGORY:
        return selected

    typed = typed.strip()
    # if someone types "electronics", use the existing "Electronics"
    for category in categories:
        if category.lower() == typed.lower():
            return category
    return typed


# shows prices like €8.90 instead of 8.9
MONEY_COLUMNS = {
    "Price": st.column_config.NumberColumn(format="€%.2f"),
    "Unit Price": st.column_config.NumberColumn(format="€%.2f"),
    "Subtotal": st.column_config.NumberColumn(format="€%.2f"),
    "Total": st.column_config.NumberColumn(format="€%.2f"),
}


def show_table(rows):
    st.dataframe(rows, use_container_width=True, hide_index=True, column_config=MONEY_COLUMNS)


def products_to_rows(products):
    rows = []
    for p in products:
        rows.append({"ID": p[0], "Name": p[1], "Category": p[2],
                     "Price": float(p[3]), "Stock": p[4]})
    return rows


def show_products_table(products):
    show_table(products_to_rows(products))


def show_clickable_products_table(products, key):
    # returns the product the user clicked on, or None
    event = st.dataframe(
        products_to_rows(products),
        use_container_width=True,
        hide_index=True,
        column_config=MONEY_COLUMNS,
        on_select="rerun",
        selection_mode="single-row",
        key=key,
    )

    clicked_rows = event.selection.rows
    if len(clicked_rows) == 0:
        return None

    row_number = clicked_rows[0]
    if row_number >= len(products):  # can happen after deleting a product
        return None
    return products[row_number]


def show_payment(payment):
    # payment = (PaymentID, Amount, Method, PaymentDate, PaymentStatus)
    st.write(f"**Payment ID:** {payment[0]}")
    st.write(f"**Amount Paid:** {money(payment[1])}")
    st.write(f"**Method:** {payment[2]}")
    st.write(f"**Date:** {payment[3]}")
    st.write(f"**Status:** {payment[4]}")


# ---------- header and login ----------

def show_header():
    if os.path.exists("assets/theme.css"):
        with open("assets/theme.css", encoding="utf-8") as file:
            st.markdown(f"<style>{file.read()}</style>", unsafe_allow_html=True)

    logo_column, title_column = st.columns([1.25, 5], vertical_alignment="center")

    with logo_column:
        if os.path.exists("assets/softech_logo.webp"):
            st.image("assets/softech_logo.webp", width=142)

    with title_column:
        st.markdown(
            '<div class="softech-brand-title">Online Store Management System</div>'
            '<div class="softech-brand-subtitle">Manage products, orders and payments</div>',
            unsafe_allow_html=True,
        )


def login_page():
    left, middle, right = st.columns([1, 2, 1])

    with middle:
        st.subheader("🔒 Admin Login")

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            clicked = st.form_submit_button("Log in")

        if clicked:
            ok, correct = safe_call("log in", check_login, username, password)

            if ok and correct:
                st.session_state.logged_in = True
                st.session_state.username = username.strip()
                st.rerun()
            elif ok:
                st.error("Wrong username or password.")


# ---------- products page ----------

def products_page():
    st.header("Product Management")

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "All Products", "Search", "Add Product", "Restock", "Delete Product", "Edit PIN",
    ])

    with tab1:
        all_products_tab()
    with tab2:
        search_tab()
    with tab3:
        add_product_tab()
    with tab4:
        restock_tab()
    with tab5:
        delete_product_tab()
    with tab6:
        pin_tab()


def all_products_tab():
    ok, products = safe_call("load products", get_all_products)
    if not ok:
        return
    if len(products) == 0:
        st.info("No products yet.")
        return

    categories = []
    for p in products:
        if p[2] not in categories:
            categories.append(p[2])
    categories.sort()

    chosen = st.selectbox("Filter by category", ["All"] + categories, key="filter")
    if chosen != "All":
        products = [p for p in products if p[2] == chosen]

    low_stock = [p[1] for p in products if p[4] < LOW_STOCK_LIMIT]
    if low_stock:
        st.warning("Low stock: " + ", ".join(low_stock))

    st.caption(f"{len(products)} product(s) · ✏️ Click a row to edit it")

    # changing the key resets the table, that's how the edit form closes after saving
    if "table_version" not in st.session_state:
        st.session_state.table_version = 0
    table_key = f"products_{chosen}_{st.session_state.table_version}"

    clicked = show_clickable_products_table(products, key=table_key)

    if clicked is not None:
        st.divider()
        edit_product_form(clicked)


def search_tab():
    search_by = st.radio("Search by", ["Name or category", "Product ID"], horizontal=True)

    if search_by == "Name or category":
        keyword = st.text_input("Enter product name or category")

        if st.button("Search"):
            ok, results = safe_call("search products", search_products, keyword)
            if ok and results:
                show_products_table(results)
            elif ok:
                st.warning("No matching products found.")

    else:
        product_id = st.number_input("Enter Product ID", min_value=1, step=1)

        if st.button("Find Product"):
            ok, product = safe_call("find the product", get_product_by_id, int(product_id))
            if ok and product:
                show_products_table([product])
            elif ok:
                st.warning("Product not found.")


def add_product_tab():
    st.subheader("Add New Product")

    ok, categories = safe_call("load categories", get_categories)
    if not ok:
        categories = []

    with st.form("add_product_form", clear_on_submit=True):
        name = st.text_input("Product Name")
        selected = st.selectbox("Category", categories + [NEW_CATEGORY])
        typed = st.text_input("New category name (only if you chose '+ New category')")
        price = st.number_input("Price (€)", min_value=0.01, value=10.00, step=0.50)
        stock = st.number_input("Stock Quantity", min_value=0, step=1)
        clicked = st.form_submit_button("Add Product")

    if clicked:
        category = choose_category(selected, typed, categories)
        ok, result = safe_call("add the product", add_products,
                               name, category, round(price, 2), int(stock))
        if ok:
            reload_with_message(f"Product '{name.strip()}' added!")


def edit_product_form(product):
    st.subheader(f"✏️ Edit: {product[1]}")

    ok, pin_is_set = safe_call("check the PIN", is_pin_configured)
    if not ok:
        return
    if not pin_is_set:
        st.warning("Set your four-digit PIN in the 'Edit PIN' tab before editing products.")
        return

    ok, categories = safe_call("load categories", get_categories)
    if not ok:
        categories = [product[2]]

    with st.form(f"edit_form_{product[0]}"):
        name = st.text_input("Product Name", value=product[1])
        category_list = categories + [NEW_CATEGORY]
        selected = st.selectbox("Category", category_list,
                                index=category_list.index(product[2]) if product[2] in category_list else 0)
        typed = st.text_input("New category name (only if you chose '+ New category')")
        price = st.number_input("Price (€)", min_value=0.01, value=float(product[3]), step=0.50)
        stock = st.number_input("Stock Quantity", min_value=0, value=int(product[4]), step=1)
        pin = st.text_input("Your four-digit PIN", type="password", max_chars=4)
        clicked = st.form_submit_button("Save Changes")

    if clicked:
        ok, pin_correct = safe_call("check the PIN", verify_pin, pin)
        if not ok:
            return
        if not pin_correct:
            st.error("Incorrect PIN. Nothing was changed.")
            return

        category = choose_category(selected, typed, categories)
        ok, result = safe_call("update the product", update_product,
                               int(product[0]), name, category, round(price, 2), int(stock))
        if ok:
            st.session_state.table_version += 1
            reload_with_message(f"Product '{name.strip()}' updated!")


def restock_tab():
    st.subheader("Restock Product")

    ok, products = safe_call("load products", get_all_products)
    if not ok or len(products) == 0:
        return

    options = {}
    for p in products:
        options[f"{p[0]} - {p[1]} (Stock: {p[4]})"] = int(p[0])

    chosen = st.selectbox("Choose a product", list(options), key="restock_choice")
    quantity = st.number_input("Units to add", min_value=1, value=10, step=1)

    if st.button("Add Stock"):
        ok, result = safe_call("update the stock", increase_product_stock,
                               options[chosen], int(quantity))
        if ok:
            reload_with_message(f"Added {int(quantity)} units.")


def delete_product_tab():
    st.subheader("Delete Product")

    ok, products = safe_call("load products", get_all_products)
    if not ok or len(products) == 0:
        return

    options = {}
    for p in products:
        options[f"{p[0]} - {p[1]}"] = int(p[0])

    chosen = st.selectbox("Choose a product", list(options), key="delete_choice")
    confirmed = st.checkbox("I confirm that I want to delete this product.")

    if st.button("Delete Product"):
        if not confirmed:
            st.warning("Please tick the box first.")
            return

        ok, deleted = safe_call("delete the product", delete_product, options[chosen])
        if ok and deleted:
            reload_with_message("Product deleted.")
        elif ok:
            st.warning("Product was not found.")


def pin_tab():
    st.subheader("Edit PIN")
    st.caption("The PIN is needed to save product edits. It is stored as a hash, never as plain digits.")

    ok, pin_is_set = safe_call("check the PIN", is_pin_configured)
    if not ok:
        return

    if not pin_is_set:
        # no PIN yet
        with st.form("set_pin_form"):
            new_pin = st.text_input("Create a four-digit PIN", type="password", max_chars=4)
            repeat_pin = st.text_input("Type it again", type="password", max_chars=4)
            clicked = st.form_submit_button("Set PIN")

        if clicked:
            if new_pin != repeat_pin:
                st.error("The two PINs are not the same.")
            else:
                ok, result = safe_call("set the PIN", set_initial_pin, new_pin)
                if ok:
                    reload_with_message("PIN set!")

    else:
        with st.form("change_pin_form"):
            current_pin = st.text_input("Current PIN", type="password", max_chars=4)
            new_pin = st.text_input("New four-digit PIN", type="password", max_chars=4)
            repeat_pin = st.text_input("Type the new PIN again", type="password", max_chars=4)
            clicked = st.form_submit_button("Change PIN")

        if clicked:
            if new_pin != repeat_pin:
                st.error("The two new PINs are not the same.")
            else:
                ok, result = safe_call("change the PIN", change_pin, current_pin, new_pin)
                if ok:
                    reload_with_message("PIN changed!")


# ---------- create order page ----------

def create_order_page():
    st.header("Create New Order")

    ok1, customers = safe_call("load customers", get_all_customers)
    ok2, products = safe_call("load products", get_all_products)
    if not ok1 or not ok2:
        return
    if len(customers) == 0:
        st.warning("No customers found.")
        return

    in_stock = [p for p in products if p[4] > 0]
    if len(in_stock) == 0:
        st.warning("No products are in stock.")
        return

    customer_options = {}
    for c in customers:
        customer_options[f"{c[0]} - {c[1]} {c[2]}"] = int(c[0])
    chosen_customer = st.selectbox("Customer", list(customer_options))

    product_options = {}
    for p in in_stock:
        product_options[f"{p[0]} - {p[1]} ({money(p[3])}) - Stock: {p[4]}"] = p
    chosen_products = st.multiselect("Products", list(product_options))

    items = []
    total = 0
    too_many = False

    for label in chosen_products:
        product = product_options[label]
        quantity = int(st.number_input(f"Quantity for {product[1]}", min_value=1, value=1,
                                       step=1, key=f"quantity_{product[0]}"))

        if quantity > product[4]:
            st.warning(f"Only {product[4]} units of {product[1]} are in stock.")
            too_many = True

        items.append((int(product[0]), quantity))
        total = total + float(product[3]) * quantity

    if items:
        st.write(f"**Order total: {money(total)}**")

    no_products = len(items) == 0
    if st.button("Create Order", disabled=no_products or too_many):
        ok, order_id = safe_call("create the order", create_order,
                                 customer_options[chosen_customer], items)
        if ok:
            st.success(f"Order #{order_id} created!")
            st.balloons()


# ---------- orders page ----------

def orders_page():
    st.header("Order Management")

    ok, orders = safe_call("load orders", get_all_orders)
    if not ok:
        return
    if len(orders) == 0:
        st.info("No orders yet.")
        return

    rows = []
    for o in orders:
        rows.append({"Order ID": o[0], "Customer": f"{o[2]} {o[3]}", "Date": str(o[4]),
                     "Status": o[5], "Total": float(o[6])})
    show_table(rows)

    options = {}
    for o in orders:
        options[f"Order {o[0]} - {o[2]} {o[3]} - {o[5]}"] = o

    tab1, tab2, tab3 = st.tabs(["Order Details", "Update Status", "Delete Order"])

    with tab1:
        order_details_tab(options)
    with tab2:
        order_status_tab(options)
    with tab3:
        delete_order_tab(options)


def order_details_tab(options):
    chosen = st.selectbox("Choose an order", list(options), key="details_choice")
    order_id = int(options[chosen][0])

    if not st.button("View Details"):
        return

    ok, order = safe_call("load the order", get_order_details, order_id)
    if not ok:
        return
    if order is None:
        st.error("Order not found.")
        return

    st.subheader(f"Order #{order[0]}")
    st.write(f"**Date:** {order[2]}")
    st.write(f"**Status:** {order[3]}")
    st.write(f"**Total:** {money(order[4])}")

    ok, items = safe_call("load the order's products", get_order_items, order_id)
    if ok:
        rows = []
        for i in items:
            rows.append({"Product": i[1], "Quantity": i[2],
                         "Unit Price": float(i[3]), "Subtotal": float(i[4])})
        show_table(rows)

    st.subheader("Payment")
    ok, payment = safe_call("load the payment", get_payment_details, order_id)
    if ok and payment:
        show_payment(payment)
    elif ok:
        st.info("Not paid yet.")


def order_status_tab(options):
    chosen = st.selectbox("Choose an order", list(options), key="status_choice")
    order = options[chosen]
    order_id = int(order[0])
    current_status = order[5]

    st.write(f"**Current status:** {current_status}")
    st.caption("Orders move one step at a time: Pending → Processing → Shipped → Delivered")

    new_status = next_status(current_status)
    if new_status is None:
        st.info(f"A {current_status} order cannot move to another status.")
        return

    if st.button(f"Move to {new_status}"):
        ok, result = safe_call("update the status", update_order_status, order_id, new_status)
        if ok:
            reload_with_message(f"Order {order_id} is now {new_status}.")


def delete_order_tab(options):
    st.warning("Deleting an order puts its products back in stock. This cannot be undone.")

    chosen = st.selectbox("Choose an order", list(options), key="delete_order_choice")
    order = options[chosen]
    order_id = int(order[0])
    status = order[5]

    ok, payment = safe_call("check the payment", get_payment_details, order_id)
    if not ok:
        return
    if payment is not None:
        st.error("This order is paid. Paid orders cannot be deleted.")
        return
    if status not in DELETABLE_STATUSES:
        st.error(f"This order is {status}. Only unpaid Pending or Processing orders can be deleted.")
        return

    confirmed = st.checkbox("I understand. Delete this order.")

    if st.button("Delete Order", disabled=not confirmed):
        ok, result = safe_call("delete the order", delete_order, order_id)
        if ok:
            reload_with_message(f"Order {order_id} deleted. Its products are back in stock.")


# ---------- payments page ----------

def payments_page():
    st.header("Payment Management")

    ok, orders = safe_call("load orders", get_all_orders)
    if not ok:
        return
    if len(orders) == 0:
        st.info("No orders yet.")
        return

    options = {}
    for o in orders:
        options[f"Order {o[0]} - {o[2]} {o[3]} - {money(o[6])}"] = o

    chosen = st.selectbox("Choose an order", list(options), key="payment_choice")
    order = options[chosen]
    order_id = int(order[0])

    st.write(f"**Customer:** {order[2]} {order[3]}")
    st.write(f"**Total:** {money(order[6])}")
    st.write(f"**Order status:** {order[5]}")

    ok, payment = safe_call("load the payment", get_payment_details, order_id)
    if not ok:
        return

    if payment is not None:
        st.success("This order is already paid.")
        show_payment(payment)
        return

    method = st.selectbox("Payment method", PAYMENT_METHODS)

    if st.button("Record Payment"):
        ok, result = safe_call("record the payment", record_payment, order_id, method)
        if ok:
            reload_with_message("Payment recorded!")


# ---------- main ----------

show_header()
show_saved_message()

if not st.session_state.get("logged_in"):
    login_page()
    st.stop()  # nothing below runs until logged in

page = st.sidebar.radio("Menu", ["Products", "Create Order", "Orders", "Payments"])
st.sidebar.write(f"Logged in as **{st.session_state.username}**")
if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.rerun()

if page == "Products":
    products_page()
elif page == "Create Order":
    create_order_page()
elif page == "Orders":
    orders_page()
else:
    payments_page()
