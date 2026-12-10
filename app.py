
import logging

import mysql.connector
import streamlit as st

from database import get_connection

from product_operations import (
    get_all_products,
    search_products,
    get_product_by_id,
    add_products,
    update_product,
    delete_product
)

from pin_security import (
    is_pin_configured,
    set_initial_pin,
    verify_pin,
    change_pin
)

from order_operations import (
    create_order,
    get_all_orders,
    get_order_details,
    update_order_status,
    record_payment,
    delete_order
)


# ==================================================
# LOGGING AND SESSION STATE
# ==================================================

logger = logging.getLogger(__name__)

DB_ERROR = object()

if "add_product_form_version" not in st.session_state:
    st.session_state.add_product_form_version = 0

if "product_added_flash" in st.session_state:
    st.toast(st.session_state.product_added_flash, icon="✅")
    del st.session_state.product_added_flash

if "product_updated_flash" in st.session_state:
    st.toast(st.session_state.product_updated_flash, icon="✅")
    del st.session_state.product_updated_flash

if "action_toast" in st.session_state:
    toast_message, toast_icon = st.session_state.pop("action_toast")
    st.toast(toast_message, icon=toast_icon)


def database_call(action, function, *args):
    """Run a database operation and handle database errors safely."""

    try:
        return function(*args)

    except mysql.connector.Error:
        logger.exception("Database error while trying to %s.", action)

        st.error(
            f"Could not {action}. Please try again later."
        )

        return DB_ERROR


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def get_customers():
    """Return all customers."""

    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CustomerID, FirstName, LastName
            FROM customer
            ORDER BY CustomerID
        """)

        return cursor.fetchall()

    finally:
        if cursor:
            cursor.close()

        connection.close()


def get_product_categories():
    """Return all existing product categories."""

    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT DISTINCT Category
            FROM Product
            WHERE Category IS NOT NULL
              AND TRIM(Category) <> ''
            ORDER BY Category
        """)

        return [
            row[0] for row in cursor.fetchall()
        ]

    finally:
        if cursor:
            cursor.close()

        connection.close()


def get_order_items(order_id):
    """Return all products belonging to an order."""

    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                oi.ProductID,
                p.Name,
                oi.Quantity,
                oi.UnitPrice,
                oi.Quantity * oi.UnitPrice
            FROM orderitem oi
            JOIN Product p ON oi.ProductID = p.ProductID
            WHERE oi.OrderID = %s
        """, (order_id,))

        return cursor.fetchall()

    finally:
        if cursor:
            cursor.close()

        connection.close()


def get_payment_details(order_id):
    """Return payment information for an order."""

    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                PaymentID,
                Amount,
                Method,
                PaymentDate,
                PaymentStatus
            FROM payment
            WHERE OrderID = %s
        """, (order_id,))

        return cursor.fetchone()

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ==================================================
# APPLICATION SETTINGS
# ==================================================

st.set_page_config(
    page_title="Online Store Management",
    page_icon="🛒",
    layout="wide"
)

# Clean white-and-orange SofTech theme across the complete management interface.
# The uploaded SofTech logo is used as an image; the brand name is not repeated as text.
st.markdown(
    """
    <style>
    :root {
    --softech-orange: #ff9900;
    --softech-orange-deep: #e68a00;
    --softech-orange-pale: #fff0d6;
    --softech-border: #ffcc80;
    --softech-ink: #232f3e;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 92% 0%, rgba(255, 153, 0, 0.25), transparent 34%),
            radial-gradient(ellipse at 5% 28%, rgba(255, 204, 128, 0.30), transparent 32%),
            linear-gradient(135deg, #ffffff 0%, #fff8ed 58%, #ffe8c2 100%);
        background-attachment: fixed;
        color: var(--softech-ink);
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #fff5e6 0%, #ffdfad 100%);
        border-right: 1px solid var(--softech-border);
    }

    [data-testid="stHeader"] {
        background: rgba(255, 255, 255, 0.90);
    }

    [data-testid="stMainBlockContainer"] {
        padding-top: 1.1rem;
    }

    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        gap: 0.22rem;
        border-bottom: 1px solid var(--softech-border);
    }

    [data-testid="stTabs"] [data-baseweb="tab"] {
        color: #59412c;
        background: rgba(255, 255, 255, 0.78);
        border: 1px solid transparent;
        border-radius: 8px 8px 0 0;
    }

    [data-testid="stTabs"] [aria-selected="true"] {
        color: #8a4308 !important;
        background: #ffecd2 !important;
        border-color: var(--softech-border) !important;
        border-bottom-color: var(--softech-orange-deep) !important;
    }

    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button {
        color: #663507;
        background: linear-gradient(180deg, #ffbd59 0%, #ff9900 100%);
        border: 1px solid #eeb36f;
        border-radius: 8px;
        transition: border-color 0.18s ease, background 0.18s ease;
    }

    [data-testid="stButton"] button:hover,
    [data-testid="stFormSubmitButton"] button:hover {
        color: #542900;
        border-color: var(--softech-orange-deep);
        background: #e68a00;
    }

    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    [data-testid="stTextArea"] textarea {
        border-color: #eec18f;
        border-radius: 8px;
        background: #ffffff;
    }

    [data-testid="stExpander"],
    [data-testid="stForm"],
    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
        border-color: var(--softech-border);
        border-radius: 10px;
        background: rgba(255, 255, 255, 0.88);
    }

    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label {
        color: var(--softech-ink);
    }

    [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
    [data-testid="stTextInput"] input:focus,
    [data-testid="stNumberInput"] input:focus,
    [data-testid="stTextArea"] textarea:focus {
        border-color: var(--softech-orange-deep);
        box-shadow: 0 0 0 1px var(--softech-orange-deep);
    }

    [data-testid="stVerticalBlock"] { gap: 0.62rem; }
    [data-testid="stHorizontalBlock"] { gap: 0.55rem; }

    .softech-brand {
        display: flex;
        align-items: center;
        gap: 22px;
        padding: 1.45rem 0 0.25rem 0;
        margin-bottom: 0.1rem;
    }
    .softech-brand img {
        width: 142px;
        height: 142px;
        object-fit: contain;
        object-position: center;
        background: #ffffff;
        border: 1px solid #f5d6b1;
        border-radius: 14px;
        padding: 4px;
    }
    .softech-brand-title {
        color: #9a4b0a;
        font-size: 1.75rem;
        font-weight: 750;
        letter-spacing: 0.01em;
        line-height: 1.25;
    }
    .softech-brand-subtitle {
        color: #6f6256;
        font-size: 1.12rem;
        font-weight: 550;
        margin-top: 0.42rem;
    }
    </style>
    """,
    unsafe_allow_html=True
)

logo_col, brand_col = st.columns([1.25, 5], vertical_alignment="center")
with logo_col:
    st.markdown(
        "<div style='height: 34px;'></div>",
        unsafe_allow_html=True
    )
    st.image("assets/softech_logo.webp", width=142)
with brand_col:
    st.markdown(
        '<div class="softech-brand-title">Online Store Management System</div>'
        '<div class="softech-brand-subtitle">Manage products, orders and payments</div>',
        unsafe_allow_html=True
    )


page = st.sidebar.selectbox(
    "Navigation",
    [
        "Products",
        "Create Order",
        "Orders",
        "Payments"
    ]
)


# ==================================================
# 1. PRODUCT MANAGEMENT
# ==================================================

if page == "Products":

    st.header("Product Management")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "All Products",
        "Search Product",
        "Add Product",
        "Change PIN",
        "Delete Product"
    ])

    with tab1:

        with st.container(border=True):
            title_col, refresh_col = st.columns([6, 0.9])
            with title_col:
                st.subheader("Available Products")
            with refresh_col:
                if st.button("↻ Refresh", use_container_width=True):
                    st.rerun()

            products = database_call("load products", get_all_products)

            if products is DB_ERROR:
                pass

            elif products:
                st.caption(f"{len(products)} product(s) in your inventory")
                # Compact, table-like product listing
                st.markdown(
                    """<style>
                    [class*="st-key-products_table"] [data-testid="stVerticalBlock"] { gap: 0.18rem; }
                    [class*="st-key-products_table"] [data-testid="stHorizontalBlock"] { gap: 0.35rem; }
                    [class*="st-key-products_table"] [data-testid="stButton"] button {
                        min-height: 1.8rem; padding: 0.15rem 0.45rem;
                    }
                    [class*="st-key-products_table"] [data-testid="stMarkdownContainer"] p {
                        margin-bottom: 0.15rem;
                    }
                    </style>""",
                    unsafe_allow_html=True
                )
                with st.container(key="products_table"):
                    header = st.columns([0.42, 0.62, 2.0, 1.35, 0.85, 0.65])
                    for column, label in zip(
                        header, ["Edit", "ID", "Name", "Category", "Price (€)", "Stock"]
                    ):
                        column.markdown(f"**{label}**")

                    st.divider()
                    for product_index, product in enumerate(products):
                        row = st.columns([0.42, 0.62, 2.0, 1.35, 0.85, 0.65], vertical_alignment="center")
                        if row[0].button("✏️", key=f"edit_product_{product[0]}", help="Edit product"):
                            st.session_state.editing_product_id = int(product[0])
                            st.session_state.pop("pending_product_update", None)
                            st.rerun()
                        row[1].write(product[0])
                        row[2].write(product[1])
                        row[3].write(product[2])
                        row[4].write(f"€{float(product[3]):.2f}")
                        row[5].write(product[4])
                        if product_index < len(products) - 1:
                            st.markdown("<hr style='margin:0.12rem 0; border:0; border-top:1px solid #f1dfca;'>", unsafe_allow_html=True)
                editing_id = st.session_state.get("editing_product_id")
                if editing_id is not None:
                    st.divider()
                    st.subheader(f"Edit Product #{editing_id}")

                    if not is_pin_configured():
                        st.warning("Set up your four-digit PIN in the Change PIN tab before editing products.")
                    else:
                        selected_product = database_call("load selected product", get_product_by_id, int(editing_id))
                        if selected_product is DB_ERROR:
                            pass
                        elif not selected_product:
                            st.warning("This product no longer exists.")
                            st.session_state.pop("editing_product_id", None)
                        else:
                            edit_categories = database_call("load product categories", get_product_categories)
                            if edit_categories is DB_ERROR:
                                edit_categories = []
                            edit_categories = list(dict.fromkeys(edit_categories + [selected_product[2]]))
                            category_choice = "Use a new category"
                            category_options = edit_categories + [category_choice]

                            with st.form(f"edit_product_form_{editing_id}"):
                                edited_name = st.text_input("Product Name", value=selected_product[1])
                                selected_edit_category = st.selectbox(
                                    "Category", category_options,
                                    index=category_options.index(selected_product[2])
                                    if selected_product[2] in category_options else 0
                                )
                                edited_new_category = st.text_input("New category (only if selected above)")
                                edited_price = st.number_input(
                                    "Price (€)", min_value=0.01, value=float(selected_product[3]), step=0.50
                                )
                                edited_stock = st.number_input(
                                    "Stock Quantity", min_value=0, value=int(selected_product[4]), step=1
                                )
                                save_edit = st.form_submit_button("Continue to PIN confirmation")

                            if save_edit:
                                final_category = (
                                    edited_new_category.strip()
                                    if selected_edit_category == category_choice
                                    else selected_edit_category
                                )
                                try:
                                    # Validate before saving pending values; no database update occurs here.
                                    from validation import validate_product
                                    clean_name, clean_category, clean_price, clean_stock = validate_product(
                                        edited_name, final_category, edited_price, int(edited_stock)
                                    )
                                    st.session_state.pending_product_update = {
                                        "product_id": int(editing_id),
                                        "name": clean_name,
                                        "category": clean_category,
                                        "price": clean_price,
                                        "stock": clean_stock,
                                    }
                                    st.rerun()
                                except ValueError as error:
                                    st.error(str(error))

                    pending_update = st.session_state.get("pending_product_update")
                    if pending_update and pending_update.get("product_id") == editing_id:
                        st.info("Confirm your four-digit PIN to save these changes.")
                        with st.form(f"confirm_product_pin_{editing_id}"):
                            edit_pin = st.text_input("Four-digit PIN", type="password", max_chars=4)
                            confirm_update = st.form_submit_button("Verify PIN and Save Changes")
                        if confirm_update:
                            try:
                                if not verify_pin(edit_pin):
                                    st.error("Incorrect PIN. No product changes were saved.")
                                else:
                                    updated = update_product(
                                        pending_update["product_id"],
                                        pending_update["name"],
                                        pending_update["category"],
                                        pending_update["price"],
                                        pending_update["stock"],
                                    )
                                    if updated:
                                        st.session_state.product_updated_flash = "Product updated successfully!"
                                        st.session_state.pop("pending_product_update", None)
                                        st.session_state.pop("editing_product_id", None)
                                        st.rerun()
                                    else:
                                        st.warning("Product was not found or no update was made.")
                            except ValueError as error:
                                st.error(str(error))
                            except mysql.connector.Error:
                                logger.exception("Database error while updating product.")
                                st.error("Could not update the product. Please try again later.")

                    if st.button("Cancel Editing", key=f"cancel_edit_{editing_id}"):
                        st.session_state.pop("editing_product_id", None)
                        st.session_state.pop("pending_product_update", None)
                        st.rerun()

            else:
                st.info("No products available.")

    with tab2:

        search_type = st.radio(
            "Search method",
            [
                "Search by name or category",
                "Find by Product ID"
            ]
        )

        if search_type == "Search by name or category":

            keyword = st.text_input(
                "Enter product name or category"
            )

            if st.button("Search"):

                try:

                    results = search_products(keyword)
                    st.toast("Product search completed.", icon="🔎")

                    if results:

                        st.dataframe(
                            [
                                {
                                    "Product ID": p[0],
                                    "Name": p[1],
                                    "Category": p[2],
                                    "Price (€)": float(p[3]),
                                    "Stock": p[4]
                                }
                                for p in results
                            ],
                            use_container_width=True,
                            hide_index=True
                        )

                    else:
                        st.warning("No matching products found.")

                except ValueError as error:
                    st.error(str(error))

                except mysql.connector.Error:

                    logger.exception(
                        "Database error while searching products."
                    )

                    st.error(
                        "Could not search products. Please try again later."
                    )

        else:

            product_id = st.number_input(
                "Enter Product ID",
                min_value=1,
                step=1
            )

            if st.button("Find Product"):

                product = database_call(
                    "find the product",
                    get_product_by_id,
                    int(product_id)
                )

                if product is DB_ERROR:
                    pass

                elif product:

                    st.toast("Product found successfully.", icon="🔎")
                    st.write(f"**Name:** {product[1]}")
                    st.write(f"**Category:** {product[2]}")
                    st.write(f"**Price:** €{product[3]}")
                    st.write(f"**Stock:** {product[4]}")

                else:
                    st.warning("Product not found.")

    with tab3:

        st.subheader("Add New Product")

        categories = database_call(
            "load product categories",
            get_product_categories
        )

        if categories is DB_ERROR:
            categories = []

        st.caption(
            "Choose an existing category or enter a new one. "
            "Examples: Electronics, Accessories, Home, Stationery."
        )

        form_version = st.session_state.add_product_form_version

        category_options = [
            "Select an existing category"
        ] + categories

        with st.form(f"add_product_form_{form_version}"):

            name = st.text_input(
                "Product Name",
                key=f"product_name_{form_version}"
            )

            selected_category = st.selectbox(
                "Choose an existing category",
                category_options,
                key=f"product_category_{form_version}"
            )

            new_category = st.text_input(
                "Or enter a new category",
                key=f"new_product_category_{form_version}"
            )

            price = st.number_input(
                "Price (€)",
                min_value=0.01,
                value=10.00,
                step=0.50,
                key=f"product_price_{form_version}"
            )

            stock = st.number_input(
                "Stock Quantity",
                min_value=0,
                step=1,
                key=f"product_stock_{form_version}"
            )

            submitted = st.form_submit_button("Add Product")

            if submitted:

                if new_category.strip():
                    category = new_category.strip()

                elif selected_category != "Select an existing category":
                    category = selected_category

                else:
                    category = ""

                try:

                    result = add_products(
                        name,
                        category,
                        price,
                        int(stock)
                    )

                except ValueError as error:

                    st.error(str(error))

                except mysql.connector.Error:

                    logger.exception(
                        "Database error while adding product."
                    )

                    st.error(
                        "Could not add the product. "
                        "Please try again later."
                    )

                else:

                    if result:

                        st.session_state.product_added_flash = (
                            "Product added successfully!"
                        )

                        st.session_state.add_product_form_version += 1

                        st.rerun()

    with tab4:

        st.subheader("Change Product Edit PIN")
        st.caption("Your PIN is required before any product edit is saved. The PIN is stored as a salted password hash.")

        try:
            configured = is_pin_configured()
        except mysql.connector.Error:
            logger.exception("Could not check PIN configuration.")
            st.error("Could not access PIN settings. Please try again later.")
            configured = None

        if configured is False:
            st.info("No PIN has been configured. Create your four-digit PIN to enable product editing.")
            with st.form("initial_product_pin_form"):
                first_pin = st.text_input("Create four-digit PIN", type="password", max_chars=4)
                confirm_first_pin = st.text_input("Confirm four-digit PIN", type="password", max_chars=4)
                setup_pin = st.form_submit_button("Set PIN")
            if setup_pin:
                try:
                    if first_pin != confirm_first_pin:
                        st.error("The PIN entries do not match.")
                    else:
                        set_initial_pin(first_pin)
                        st.toast("PIN configured successfully.", icon="🔐")
                        st.rerun()
                except ValueError as error:
                    st.error(str(error))
                except mysql.connector.Error:
                    logger.exception("Database error while setting initial PIN.")
                    st.error("Could not set the PIN. Please try again.")

        elif configured is True:
            with st.form("change_product_pin_form"):
                current_pin = st.text_input("Current PIN", type="password", max_chars=4)
                new_pin = st.text_input("New four-digit PIN", type="password", max_chars=4)
                confirm_new_pin = st.text_input("Confirm new PIN", type="password", max_chars=4)
                change_pin_button = st.form_submit_button("Change PIN")
            if change_pin_button:
                try:
                    if new_pin != confirm_new_pin:
                        st.error("The new PIN entries do not match.")
                    else:
                        change_pin(current_pin, new_pin)
                        st.toast("PIN changed successfully.", icon="🔐")
                        st.rerun()
                except ValueError as error:
                    st.error(str(error))
                except mysql.connector.Error:
                    logger.exception("Database error while changing PIN.")
                    st.error("Could not change the PIN. Please try again.")

    with tab5:

        st.subheader("Delete Product")

        products = database_call(
            "load products",
            get_all_products
        )

        if products is DB_ERROR:
            pass

        elif products:

            product_options = {
                f"{p[0]} - {p[1]}": p[0]
                for p in products
            }

            selected_product = st.selectbox(
                "Select product",
                list(product_options.keys())
            )

            confirm_delete = st.checkbox(
                "I confirm that I want to delete this product."
            )

            if st.button("Delete Selected Product"):

                if not confirm_delete:

                    st.warning(
                        "Please confirm before deleting."
                    )

                else:

                    try:

                        result = delete_product(
                            int(product_options[selected_product])
                        )

                    except ValueError as error:

                        st.error(str(error))

                    except mysql.connector.Error:

                        logger.exception(
                            "Database error while deleting product."
                        )

                        st.error(
                            "Could not delete the product. "
                            "It may be linked to an existing order."
                        )

                    else:

                        if result:

                            st.session_state.action_toast = (
                                "Product deleted successfully!", "🗑️"
                            )
                            st.rerun()

                        else:

                            st.warning(
                                "Product was not found or was not deleted."
                            )

        else:
            st.info("No products available.")


# ==================================================
# 2. CREATE ORDER
# ==================================================

elif page == "Create Order":

    st.header("Create New Order")

    customers = database_call(
        "load customers",
        get_customers
    )

    products = database_call(
        "load products",
        get_all_products
    )

    if customers is DB_ERROR or products is DB_ERROR:
        pass

    elif not customers:

        st.warning("No customers found in the database.")

    elif not products:

        st.warning("No products available.")

    else:

        customer_options = {
            f"{c[0]} - {c[1]} {c[2]}": c[0]
            for c in customers
        }

        selected_customer = st.selectbox(
            "Select Customer",
            list(customer_options.keys())
        )

        available_products = [
            p for p in products if p[4] > 0
        ]

        if not available_products:

            st.warning("There are no products currently in stock.")

        else:

            product_options = {
                f"{p[0]} - {p[1]} (€{p[3]}) - Stock: {p[4]}": p
                for p in available_products
            }

            selected_products = st.multiselect(
                "Select Products",
                list(product_options.keys())
            )

            items = []
            invalid_quantity = False

            for selected in selected_products:

                product = product_options[selected]
                available_stock = int(product[4])

                quantity = st.number_input(
                    f"Quantity for {product[1]}",
                    min_value=1,
                    value=1,
                    step=1,
                    key=f"quantity_{product[0]}"
                )

                quantity = int(quantity)

                if quantity > available_stock:

                    st.warning(
                        f"Low stock: only {available_stock} units of "
                        f"{product[1]} are available. "
                        f"You entered {quantity}."
                    )

                    invalid_quantity = True

                items.append(
                    (int(product[0]), quantity)
                )

            if items:

                total = sum(
                    product_options[selected][3] * quantity
                    for selected, (_, quantity) in zip(
                        selected_products,
                        items
                    )
                )

                st.write(f"**Order Total: €{total:.2f}**")

            if st.button(
                "Create Order",
                disabled=not items or invalid_quantity
            ):

                customer_id = int(
                    customer_options[selected_customer]
                )

                try:

                    order_id = create_order(
                        customer_id,
                        items
                    )

                except ValueError as error:

                    st.error(str(error))

                except mysql.connector.Error:

                    logger.exception(
                        "Database error while creating order."
                    )

                    st.error(
                        "Could not create the order. "
                        "Please try again later."
                    )

                else:

                    st.success(
                        f"Order created successfully! Order ID: {order_id}"
                    )
                    st.toast(
                        f"Order {order_id} created successfully!",
                        icon="🛍️"
                    )
                    st.balloons()


# ==================================================
# 3. ORDER MANAGEMENT
# ==================================================

elif page == "Orders":

    st.header("Order Management")

    orders = database_call(
        "load orders",
        get_all_orders
    )

    if orders is DB_ERROR:
        pass

    elif orders:

        st.subheader("All Orders")

        st.dataframe(
            [
                {
                    "Order ID": o[0],
                    "Customer ID": o[1],
                    "Customer": f"{o[2]} {o[3]}",
                    "Order Date": str(o[4]),
                    "Status": o[5],
                    "Total (€)": float(o[6])
                }
                for o in orders
            ],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        tab1, tab2, tab3 = st.tabs([
            "Order Details",
            "Update Order Status",
            "Delete Order"
        ])

        # --------------------------------------------------
        # ORDER DETAILS
        # --------------------------------------------------

        with tab1:

            order_ids = [
                o[0] for o in orders
            ]

            selected_order = st.selectbox(
                "Select Order ID",
                order_ids,
                key="details_order"
            )

            if st.button("View Order Details"):

                order = database_call(
                    "load order details",
                    get_order_details,
                    int(selected_order)
                )

                if order is DB_ERROR:
                    pass

                elif order:

                    st.subheader(f"Order #{order[0]}")

                    col1, col2 = st.columns(2)

                    col1.write(f"**Customer ID:** {order[1]}")
                    col1.write(f"**Order Date:** {order[2]}")

                    col2.write(f"**Status:** {order[3]}")
                    col2.write(f"**Total:** €{order[4]}")

                    order_items = database_call(
                        "load order products",
                        get_order_items,
                        int(selected_order)
                    )

                    if order_items is not DB_ERROR:

                        st.subheader("Products in this order")

                        if order_items:

                            st.dataframe(
                                [
                                    {
                                        "Product ID": i[0],
                                        "Product": i[1],
                                        "Quantity": i[2],
                                        "Unit Price (€)": float(i[3]),
                                        "Subtotal (€)": float(i[4])
                                    }
                                    for i in order_items
                                ],
                                use_container_width=True,
                                hide_index=True
                            )

                        else:
                            st.info("No products found for this order.")

                    st.divider()
                    st.subheader("Payment Information")

                    payment = database_call(
                        "load payment information",
                        get_payment_details,
                        int(selected_order)
                    )

                    if payment is DB_ERROR:
                        pass

                    elif payment:

                        st.success(
                            f"Payment recorded — {payment[4]}"
                        )

                        payment_col1, payment_col2 = st.columns(2)

                        payment_col1.metric(
                            "Payment Status",
                            payment[4]
                        )

                        payment_col2.metric(
                            "Payment Method",
                            payment[2]
                        )

                        payment_col3, payment_col4 = st.columns(2)

                        payment_col3.write(
                            f"**Payment ID:** {payment[0]}"
                        )

                        payment_col4.write(
                            f"**Amount Paid:** €{payment[1]}"
                        )

                        st.write(
                            f"**Payment Date:** {payment[3]}"
                        )

                    else:

                        st.info(
                            "Payment has not yet been recorded for this order."
                        )

                else:
                    st.error("Order not found.")

        # --------------------------------------------------
        # UPDATE ORDER STATUS
        # --------------------------------------------------

        with tab2:

            selected_status_order = st.selectbox(
                "Select Order",
                [o[0] for o in orders],
                key="status_order"
            )

            new_status = st.selectbox(
                "New Order Status",
                [
                    "Pending",
                    "Processing",
                    "Shipped",
                    "Delivered"
                ]
            )

            if st.button("Update Status"):

                try:

                    result = update_order_status(
                        int(selected_status_order),
                        new_status
                    )

                except ValueError as error:

                    st.error(str(error))

                except mysql.connector.Error:

                    logger.exception(
                        "Database error while updating order status."
                    )

                    st.error(
                        "Could not update the order status. "
                        "Please try again later."
                    )

                else:

                    if result:

                        st.session_state.action_toast = (
                            "Order status updated successfully!", "🔄"
                        )
                        st.rerun()

                    else:

                        st.warning(
                            "Order not found or status was unchanged."
                        )

        # --------------------------------------------------
        # DELETE ORDER
        # --------------------------------------------------

        with tab3:

            st.subheader("Delete an Unpaid Order")

            st.warning(
                "Deleting an order restores its product quantities "
                "to stock. This action cannot be undone."
            )

            delete_order_options = {
                (
                    f"Order {o[0]} - {o[2]} {o[3]} "
                    f"- {o[5]} - €{o[6]}"
                ): o[0]
                for o in orders
            }

            selected_delete_order = st.selectbox(
                "Select an order to delete",
                list(delete_order_options.keys()),
                key="delete_order_selection"
            )

            selected_delete_order_id = int(
                delete_order_options[selected_delete_order]
            )

            delete_order_info = database_call(
                "check selected order",
                get_order_details,
                selected_delete_order_id
            )

            delete_payment_info = database_call(
                "check order payment",
                get_payment_details,
                selected_delete_order_id
            )

            if (
                delete_order_info is not DB_ERROR
                and delete_payment_info is not DB_ERROR
            ):

                current_status = delete_order_info[3]

                if delete_payment_info:

                    st.error(
                        "This order has a recorded payment. "
                        "It cannot be deleted."
                    )

                elif current_status in ("Shipped", "Delivered"):

                    st.error(
                        f"This order is {current_status}. "
                        "Shipped and Delivered orders cannot be deleted."
                    )

                elif current_status not in ("Pending", "Processing"):

                    st.error(
                        "This order cannot be deleted because its status "
                        "does not allow deletion."
                    )

                else:

                    st.info(
                        f"Order status: {current_status}. "
                        "No payment has been recorded. "
                        "This order can be deleted."
                    )

                    confirm_delete_order = st.checkbox(
                        "I understand that this will delete the order "
                        "and restore its products to stock.",
                        key="confirm_delete_order"
                    )

                    if st.button(
                        "Delete Selected Order",
                        disabled=not confirm_delete_order
                    ):

                        try:

                            result = delete_order(
                                selected_delete_order_id
                            )

                        except ValueError as error:

                            st.error(str(error))

                        except mysql.connector.Error:

                            logger.exception(
                                "Database error while deleting order."
                            )

                            st.error(
                                "Could not delete the order. "
                                "No changes have been saved."
                            )

                        else:

                            if result:

                                st.session_state.action_toast = (
                                    f"Order {selected_delete_order_id} deleted. "
                                    "Product stock was restored.",
                                    "🗑️"
                                )
                                st.rerun()

                            else:

                                st.error("The order could not be deleted.")

    else:
        st.info("No orders found.")


# ==================================================
# 4. PAYMENT MANAGEMENT
# ==================================================

elif page == "Payments":

    st.header("Payment Management")

    orders = database_call(
        "load orders",
        get_all_orders
    )

    if orders is DB_ERROR:
        pass

    elif orders:

        order_options = {
            f"Order {o[0]} - {o[2]} {o[3]} - €{o[6]}": o
            for o in orders
        }

        selected_payment_order = st.selectbox(
            "Select Order",
            list(order_options.keys())
        )

        order = order_options[selected_payment_order]
        order_id = int(order[0])

        st.subheader("Order Information")

        col1, col2 = st.columns(2)

        col1.write(f"**Order ID:** {order_id}")
        col1.write(f"**Customer:** {order[2]} {order[3]}")

        col2.write(f"**Order Total:** €{order[6]}")
        col2.write(f"**Order Status:** {order[5]}")

        st.divider()

        payment = database_call(
            "load payment information",
            get_payment_details,
            order_id
        )

        if payment is DB_ERROR:
            pass

        elif payment:

            st.subheader("Payment Information")

            col1, col2 = st.columns(2)

            col1.metric(
                "Payment Status",
                payment[4]
            )

            col2.metric(
                "Payment Method",
                payment[2]
            )

            col3, col4 = st.columns(2)

            col3.write(f"**Payment ID:** {payment[0]}")
            col4.write(f"**Amount Paid:** €{payment[1]}")

            st.write(f"**Payment Date:** {payment[3]}")

            st.success(
                "Payment has already been recorded successfully."
            )

        else:

            st.subheader("Record New Payment")

            method = st.selectbox(
                "Payment Method",
                [
                    "Cash",
                    "Card",
                    "Bank Transfer",
                    "Online"
                ]
            )

            if st.button("Record Payment"):

                try:

                    result = record_payment(
                        order_id,
                        method
                    )

                except ValueError as error:

                    st.error(str(error))

                except mysql.connector.Error:

                    logger.exception(
                        "Database error while recording payment."
                    )

                    st.error(
                        "Could not record the payment. "
                        "Please try again later."
                    )

                else:

                    if result:

                        st.session_state.action_toast = (
                            "Payment recorded successfully!", "💳"
                        )
                        st.rerun()

    else:

        st.info("No orders available for payment.")
