# tests for order_operations.py (fake database, no MySQL needed)

from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from mysql.connector import Error

import order_operations


@pytest.fixture
def fake_db():
    connection = MagicMock()
    cursor = MagicMock()
    connection.cursor.return_value = cursor

    with patch("order_operations.get_connection", return_value=connection):
        yield connection, cursor


def all_sql_sent(cursor):
    # all the SQL that was sent, as one string
    text = ""
    for call in cursor.execute.call_args_list:
        text += call.args[0] + "\n"
    return text


class TestNextStatus:
    @pytest.mark.parametrize("current, expected", [
        ("Pending", "Processing"),
        ("Processing", "Shipped"),
        ("Shipped", "Delivered"),
        ("Delivered", None),
        ("Cancelled", None),
    ])
    def test_next_status(self, current, expected):
        assert order_operations.next_status(current) == expected


class TestCreateOrder:
    def test_creates_order(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [
            (1,),  # customer exists
            (Decimal("29.99"), 10),  # price, stock
        ]
        cursor.rowcount = 1
        cursor.lastrowid = 42  # new order id

        assert order_operations.create_order(1, [(1, 2)]) == 42

        sql = all_sql_sent(cursor)
        assert "INSERT INTO orders" in sql
        assert "INSERT INTO OrderItem" in sql
        assert "StockQuantity - %s" in sql
        # total = 2 x 29.99
        assert cursor.execute.call_args.args[1] == (Decimal("59.98"), 42)
        connection.commit.assert_called_once()

    def test_same_product_twice_is_added_together(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [(1,), (Decimal("10.00"), 10)]
        cursor.rowcount = 1
        cursor.lastrowid = 7

        order_operations.create_order(1, [(1, 2), (1, 3)])

        # 5 x 10.00
        assert cursor.execute.call_args.args[1] == (Decimal("50.00"), 7)

    def test_not_enough_stock(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [(1,), (Decimal("29.99"), 1)]  # only 1 in stock

        with pytest.raises(ValueError, match="Insufficient stock"):
            order_operations.create_order(1, [(1, 5)])

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()

    def test_customer_not_found(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        with pytest.raises(ValueError, match="Customer not found"):
            order_operations.create_order(99, [(1, 1)])

    def test_product_not_found(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [(1,), None]

        with pytest.raises(ValueError, match="was not found"):
            order_operations.create_order(1, [(99, 1)])

    @pytest.mark.parametrize("customer_id, items", [
        (0, [(1, 1)]),  # bad customer
        (1, []),  # no products
        (1, [(1, 0)]),  # quantity 0
        (1, [(1, -2)]),  # negative quantity
    ])
    def test_bad_input_is_rejected(self, fake_db, customer_id, items):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            order_operations.create_order(customer_id, items)

        cursor.execute.assert_not_called()

    def test_database_error_undoes_everything(self, fake_db):
        connection, cursor = fake_db
        cursor.execute.side_effect = Error(msg="Lost connection", errno=2013)

        with pytest.raises(Error):
            order_operations.create_order(1, [(1, 1)])

        connection.rollback.assert_called_once()
        connection.close.assert_called_once()


class TestReading:
    def test_get_all_orders(self, fake_db):
        connection, cursor = fake_db
        order = (1, 1, "John", "Smith", "2025-01-15", "Pending", Decimal("59.98"))
        cursor.fetchall.return_value = [order]

        assert order_operations.get_all_orders() == [order]

    def test_get_order_details(self, fake_db):
        connection, cursor = fake_db
        order = (1, 1, "2025-01-15", "Pending", Decimal("59.98"))
        cursor.fetchone.return_value = order

        assert order_operations.get_order_details(1) == order

    def test_get_all_customers(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = [(1, "John", "Smith")]

        assert order_operations.get_all_customers() == [(1, "John", "Smith")]

    def test_get_order_items(self, fake_db):
        connection, cursor = fake_db
        item = (1, "Mouse", 2, Decimal("29.99"), Decimal("59.98"))
        cursor.fetchall.return_value = [item]

        assert order_operations.get_order_items(1) == [item]

    def test_unpaid_order_has_no_payment(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        assert order_operations.get_payment_details(1) is None

    @pytest.mark.parametrize("bad_id", [0, -1, "1", None])
    def test_bad_order_id_is_rejected(self, fake_db, bad_id):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            order_operations.get_order_details(bad_id)

        cursor.execute.assert_not_called()


class TestUpdateOrderStatus:
    def test_moves_to_the_next_status(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = ("Pending",)

        assert order_operations.update_order_status(5, "Processing") is True

        assert cursor.execute.call_args.args[1] == ("Processing", 5)
        connection.commit.assert_called_once()

    def test_cannot_skip_a_step(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = ("Pending",)

        with pytest.raises(ValueError, match="can only move to Processing"):
            order_operations.update_order_status(5, "Delivered")

        connection.commit.assert_not_called()

    def test_cannot_go_back(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = ("Shipped",)

        with pytest.raises(ValueError):
            order_operations.update_order_status(5, "Pending")

    @pytest.mark.parametrize("final_status", ["Delivered", "Cancelled"])
    def test_final_status_cannot_change(self, fake_db, final_status):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (final_status,)

        with pytest.raises(ValueError, match="cannot move to another status"):
            order_operations.update_order_status(5, "Processing")

    def test_order_not_found(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        with pytest.raises(ValueError, match="Order not found"):
            order_operations.update_order_status(999, "Processing")

    @pytest.mark.parametrize("status", ["pending", "Lost", ""])
    def test_unknown_status_is_rejected(self, fake_db, status):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            order_operations.update_order_status(5, status)

        cursor.execute.assert_not_called()


class TestDeleteOrder:
    def test_deletes_order_and_puts_stock_back(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [("Pending",), None]  # status Pending, no payment
        cursor.fetchall.return_value = [(1, 2), (3, 1)]  # (ProductID, Quantity)

        assert order_operations.delete_order(5) is True

        sql = all_sql_sent(cursor)
        assert "StockQuantity + %s" in sql  # stock goes back up
        assert "DELETE FROM OrderItem" in sql
        assert "DELETE FROM orders" in sql
        connection.commit.assert_called_once()

    def test_paid_order_cannot_be_deleted(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [("Pending",), (10,)]  # a payment exists

        with pytest.raises(ValueError, match="recorded payment"):
            order_operations.delete_order(5)

        connection.commit.assert_not_called()

    @pytest.mark.parametrize("status", ["Shipped", "Delivered", "Cancelled"])
    def test_only_pending_or_processing_can_be_deleted(self, fake_db, status):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (status,)

        with pytest.raises(ValueError, match="Only Pending or Processing"):
            order_operations.delete_order(5)


class TestRecordPayment:
    def test_records_payment(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [(Decimal("59.98"), "Pending"), None]  # order, no payment yet

        assert order_operations.record_payment(5, "Card") is True

        assert "INSERT INTO Payment" in all_sql_sent(cursor)
        assert cursor.execute.call_args.args[1] == ("Processing", 5)
        connection.commit.assert_called_once()

    def test_already_paid(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [(Decimal("59.98"), "Processing"), (1,)]

        with pytest.raises(ValueError, match="already been recorded"):
            order_operations.record_payment(5, "Card")

        connection.commit.assert_not_called()

    @pytest.mark.parametrize("method", ["Credit Card", "PayPal", "", "card"])
    def test_unknown_payment_method_is_rejected(self, fake_db, method):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            order_operations.record_payment(5, method)

        cursor.execute.assert_not_called()
