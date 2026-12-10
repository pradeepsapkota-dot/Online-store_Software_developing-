from decimal import Decimal, InvalidOperation

MAX_PRODUCT_NAME_LENGTH = 100   # VARCHAR(100) in the database
MAX_CATEGORY_LENGTH = 50
MAX_PRICE = Decimal("99999999.99")

ORDER_STATUSES = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]
PAYMENT_METHODS = ["Cash", "Card", "Bank Transfer", "Online"]


def is_whole_number(value):
    # type() instead of isinstance() because True would count as 1
    return type(value) == int and value >= 0


def validate_product(name, category, price, stock):
    if not isinstance(name, str) or name.strip() == "":
        raise ValueError("Product name cannot be empty.")

    if not isinstance(category, str) or category.strip() == "":
        raise ValueError("Product category cannot be empty.")

    name = name.strip()
    category = category.strip()

    if len(name) > MAX_PRODUCT_NAME_LENGTH:
        raise ValueError("Product name cannot exceed 100 characters.")

    if len(category) > MAX_CATEGORY_LENGTH:
        raise ValueError("Category cannot exceed 50 characters.")

    # Decimal for money, float can give 10.299999
    try:
        price = Decimal(str(price))
    except (InvalidOperation, ValueError):
        raise ValueError("Price must be a valid number.")

    if not price.is_finite() or price <= 0:
        raise ValueError("Price must be greater than zero.")

    if price > MAX_PRICE:
        raise ValueError("Price is too large.")

    if price != round(price, 2):
        raise ValueError("Price cannot have more than two decimal places.")

    if not is_whole_number(stock):
        raise ValueError("Stock quantity must be a whole number, 0 or more.")

    return name, category, price, stock


def validate_product_id(product_id):
    if not is_whole_number(product_id) or product_id == 0:
        raise ValueError("Product ID must be a positive whole number.")
    return product_id


def validate_order_id(order_id):
    if not is_whole_number(order_id) or order_id == 0:
        raise ValueError("Order ID must be a positive whole number.")
    return order_id


def validate_restock_quantity(quantity):
    if not is_whole_number(quantity) or quantity == 0:
        raise ValueError("Restock quantity must be a positive whole number.")
    return quantity


def validate_order(customer_id, items):
    # items = [(product_id, quantity), ...]
    if not is_whole_number(customer_id) or customer_id == 0:
        raise ValueError("Please select a valid customer.")

    if not isinstance(items, (list, tuple)) or len(items) == 0:
        raise ValueError("An order must contain at least one product.")

    for item in items:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError("Invalid order item.")

        product_id, quantity = item

        if not is_whole_number(product_id) or product_id == 0:
            raise ValueError("Invalid product ID.")

        if not is_whole_number(quantity) or quantity == 0:
            raise ValueError("Product quantity must be greater than zero.")

    return customer_id, items


def validate_order_status(status):
    if status not in ORDER_STATUSES:
        raise ValueError("Please select a valid order status.")
    return status


def validate_payment(order_id, method):
    validate_order_id(order_id)

    if method not in PAYMENT_METHODS:
        raise ValueError("Please select a valid payment method.")

    return order_id, method


def validate_search_keyword(keyword):
    if not isinstance(keyword, str) or keyword.strip() == "":
        raise ValueError("Please enter a product name or category to search.")
    return keyword.strip()
