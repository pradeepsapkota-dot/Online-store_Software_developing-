from decimal import Decimal

from database import get_connection
from validation import validate_order, validate_order_id, validate_order_status, validate_payment

# Delivered and Cancelled can't change anymore
NEXT_STATUS = {
    "Pending": "Processing",
    "Processing": "Shipped",
    "Shipped": "Delivered",
    "Delivered": None,
    "Cancelled": None,
}

# only if the order isn't paid yet
DELETABLE_STATUSES = ["Pending", "Processing"]


def next_status(current_status):
    return NEXT_STATUS.get(current_status)


def get_all_orders():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT o.OrderID, o.CustomerID, c.FirstName, c.LastName, "
            "o.OrderDate, o.OrderStatus, o.TotalAmount "
            "FROM orders o JOIN Customer c ON o.CustomerID = c.CustomerID "
            "ORDER BY o.OrderID"
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_order_details(order_id):
    validate_order_id(order_id)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT OrderID, CustomerID, OrderDate, OrderStatus, TotalAmount "
            "FROM orders WHERE OrderID = %s",
            (order_id,)
        )
        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


def get_order_items(order_id):
    validate_order_id(order_id)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT oi.ProductID, p.Name, oi.Quantity, oi.UnitPrice, "
            "oi.Quantity * oi.UnitPrice "
            "FROM OrderItem oi JOIN Product p ON oi.ProductID = p.ProductID "
            "WHERE oi.OrderID = %s ORDER BY oi.ProductID",
            (order_id,)
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_payment_details(order_id):
    validate_order_id(order_id)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT PaymentID, Amount, Method, PaymentDate, PaymentStatus "
            "FROM Payment WHERE OrderID = %s",
            (order_id,)
        )
        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


def get_all_customers():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT CustomerID, FirstName, LastName FROM Customer ORDER BY CustomerID")
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def create_order(customer_id, items):
    # items = [(product_id, quantity), ...], returns the new OrderID
    validate_order(customer_id, items)

    # same product twice in the list? add the quantities together
    quantities = {}
    for product_id, quantity in items:
        if product_id in quantities:
            quantities[product_id] += quantity
        else:
            quantities[product_id] = quantity

    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.start_transaction()

        cursor.execute("SELECT CustomerID FROM Customer WHERE CustomerID = %s", (customer_id,))
        if cursor.fetchone() is None:
            raise ValueError("Customer not found.")

        # FOR UPDATE locks the row so two orders can't buy the last item at the same time
        prices = {}
        for product_id, quantity in quantities.items():
            cursor.execute(
                "SELECT Price, StockQuantity FROM Product WHERE ProductID = %s FOR UPDATE",
                (product_id,)
            )
            product = cursor.fetchone()

            if product is None:
                raise ValueError(f"Product ID {product_id} was not found.")

            price, stock = product
            if quantity > stock:
                raise ValueError(
                    f"Insufficient stock for product ID {product_id}. "
                    f"Requested: {quantity}. Available: {stock}."
                )
            prices[product_id] = Decimal(str(price))

        # total is 0 for now, we update it at the end
        cursor.execute(
            "INSERT INTO orders (CustomerID, OrderStatus, TotalAmount) VALUES (%s, %s, %s)",
            (customer_id, "Pending", Decimal("0.00"))
        )
        order_id = cursor.lastrowid

        total = Decimal("0.00")
        for product_id, quantity in quantities.items():
            cursor.execute(
                "INSERT INTO OrderItem (OrderID, ProductID, Quantity, UnitPrice) "
                "VALUES (%s, %s, %s, %s)",
                (order_id, product_id, quantity, prices[product_id])
            )
            cursor.execute(
                "UPDATE Product SET StockQuantity = StockQuantity - %s "
                "WHERE ProductID = %s AND StockQuantity >= %s",
                (quantity, product_id, quantity)
            )
            if cursor.rowcount == 0:
                raise ValueError(
                    f"Stock changed while creating the order for product ID {product_id}. "
                    "Please try again."
                )
            total += prices[product_id] * quantity

        cursor.execute(
            "UPDATE orders SET TotalAmount = %s WHERE OrderID = %s",
            (total, order_id)
        )

        connection.commit()
        return order_id

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def update_order_status(order_id, status):
    validate_order_id(order_id)
    validate_order_status(status)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.start_transaction()

        cursor.execute("SELECT OrderStatus FROM orders WHERE OrderID = %s FOR UPDATE", (order_id,))
        row = cursor.fetchone()
        if row is None:
            raise ValueError("Order not found.")

        current_status = row[0]
        allowed_status = next_status(current_status)

        if status == current_status:
            raise ValueError(f"The order is already {current_status}.")
        if allowed_status is None:
            raise ValueError(f"A {current_status} order cannot move to another status.")
        if status != allowed_status:
            raise ValueError(
                f"Invalid status change. An order with status {current_status} "
                f"can only move to {allowed_status}."
            )

        cursor.execute("UPDATE orders SET OrderStatus = %s WHERE OrderID = %s", (status, order_id))
        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def delete_order(order_id):
    validate_order_id(order_id)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.start_transaction()

        cursor.execute("SELECT OrderStatus FROM orders WHERE OrderID = %s FOR UPDATE", (order_id,))
        row = cursor.fetchone()
        if row is None:
            raise ValueError("Order not found.")

        status = row[0]
        if status not in DELETABLE_STATUSES:
            raise ValueError(
                "Only Pending or Processing orders can be deleted. "
                "Shipped and Delivered orders cannot be deleted."
            )

        cursor.execute("SELECT PaymentID FROM Payment WHERE OrderID = %s", (order_id,))
        if cursor.fetchone() is not None:
            raise ValueError("This order has a recorded payment and cannot be deleted.")

        # put the products back in stock
        cursor.execute("SELECT ProductID, Quantity FROM OrderItem WHERE OrderID = %s", (order_id,))
        order_items = cursor.fetchall()

        for product_id, quantity in order_items:
            cursor.execute(
                "UPDATE Product SET StockQuantity = StockQuantity + %s WHERE ProductID = %s",
                (quantity, product_id)
            )

        # OrderItem first because of the foreign key
        cursor.execute("DELETE FROM OrderItem WHERE OrderID = %s", (order_id,))
        cursor.execute("DELETE FROM orders WHERE OrderID = %s", (order_id,))

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def record_payment(order_id, method):
    validate_payment(order_id, method)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.start_transaction()

        cursor.execute(
            "SELECT TotalAmount, OrderStatus FROM orders WHERE OrderID = %s FOR UPDATE",
            (order_id,)
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError("Order not found.")

        amount, status = row

        cursor.execute("SELECT PaymentID FROM Payment WHERE OrderID = %s", (order_id,))
        if cursor.fetchone() is not None:
            raise ValueError("A payment has already been recorded for this order.")

        cursor.execute(
            "INSERT INTO Payment (OrderID, Amount, Method, PaymentDate, PaymentStatus) "
            "VALUES (%s, %s, %s, CURRENT_TIMESTAMP, %s)",
            (order_id, amount, method, "Paid")
        )

        # paid orders go from Pending to Processing
        if status == "Pending":
            cursor.execute(
                "UPDATE orders SET OrderStatus = %s WHERE OrderID = %s",
                ("Processing", order_id)
            )

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
