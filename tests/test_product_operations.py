# tests for product_operations.py
# uses a fake database, so MySQL doesn't have to be running

from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from mysql.connector import Error, IntegrityError

import product_operations

MOUSE = (1, "Mouse", "Electronics", Decimal("29.99"), 10)
KEYBOARD = (2, "Keyboard", "Electronics", Decimal("89.99"), 5)


@pytest.fixture
def fake_db():
    connection = MagicMock()
    cursor = MagicMock()
    connection.cursor.return_value = cursor

    with patch("product_operations.get_connection", return_value=connection):
        yield connection, cursor


def sent_values(cursor):
    # values sent with the last query
    return cursor.execute.call_args.args[1]


class TestGetAllProducts:
    def test_returns_products(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = [MOUSE, KEYBOARD]

        assert product_operations.get_all_products() == [MOUSE, KEYBOARD]

    def test_empty_table(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = []

        assert product_operations.get_all_products() == []

    def test_closes_connection(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = []

        product_operations.get_all_products()

        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    def test_closes_connection_even_after_an_error(self, fake_db):
        connection, cursor = fake_db
        cursor.execute.side_effect = Error(msg="Lost connection", errno=2013)

        with pytest.raises(Error):
            product_operations.get_all_products()

        connection.close.assert_called_once()


class TestGetCategories:
    def test_returns_a_simple_list(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = [("Electronics",), ("Home",)]

        assert product_operations.get_categories() == ["Electronics", "Home"]

    def test_no_categories(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = []

        assert product_operations.get_categories() == []


class TestSearchProducts:
    def test_finds_products(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = [MOUSE]

        assert product_operations.search_products("Mouse") == [MOUSE]
        assert sent_values(cursor) == ("%Mouse%", "%Mouse%")

    def test_removes_extra_spaces(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = []

        product_operations.search_products("  mouse  ")

        assert sent_values(cursor) == ("%mouse%", "%mouse%")

    @pytest.mark.parametrize("keyword", ["", "   ", None])
    def test_empty_keyword_is_rejected(self, fake_db, keyword):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            product_operations.search_products(keyword)

        cursor.execute.assert_not_called()  # the database was never asked

    def test_sql_injection_is_sent_as_data(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchall.return_value = []
        evil = "'; DROP TABLE Product; --"

        product_operations.search_products(evil)

        sql = cursor.execute.call_args.args[0]
        assert "DROP TABLE" not in sql
        assert evil in sent_values(cursor)[0]


class TestGetProductById:
    def test_found(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = MOUSE

        assert product_operations.get_product_by_id(1) == MOUSE
        assert sent_values(cursor) == (1,)

    def test_not_found(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        assert product_operations.get_product_by_id(999) is None

    @pytest.mark.parametrize("bad_id", [0, -1, "abc", None, 1.5])
    def test_bad_id_is_rejected(self, fake_db, bad_id):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            product_operations.get_product_by_id(bad_id)

        cursor.execute.assert_not_called()


class TestAddProducts:
    def test_adds_product(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None  # the name is not used yet

        assert product_operations.add_products("Mouse", "Electronics", 29.99, 10) is True

        assert sent_values(cursor) == ("Mouse", "Electronics", Decimal("29.99"), 10)
        connection.commit.assert_called_once()

    def test_removes_extra_spaces(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        product_operations.add_products("  Mouse ", " Electronics ", 29.99, 10)

        assert sent_values(cursor)[0] == "Mouse"
        assert sent_values(cursor)[1] == "Electronics"

    def test_duplicate_name_is_rejected(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (1,)  # a product with this name exists

        with pytest.raises(ValueError, match="already exists"):
            product_operations.add_products("mouse", "Electronics", 29.99, 10)

        connection.commit.assert_not_called()
        connection.rollback.assert_called_once()

    def test_zero_stock_is_allowed(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        assert product_operations.add_products("Sticker", "Promo", 0.50, 0) is True

    @pytest.mark.parametrize("name, category, price, stock", [
        ("", "Electronics", 9.99, 1),  # empty name
        ("   ", "Electronics", 9.99, 1),  # only spaces
        ("Mouse", "", 9.99, 1),  # empty category
        ("A" * 101, "Electronics", 9.99, 1),  # name too long
        ("Mouse", "Electronics", 0, 1),  # price 0
        ("Mouse", "Electronics", -5, 1),  # negative price
        ("Mouse", "Electronics", "abc", 1),  # price is not a number
        ("Mouse", "Electronics", 9.999, 1),  # 3 decimals
        ("Mouse", "Electronics", 9.99, -1),  # negative stock
        ("Mouse", "Electronics", 9.99, 2.5),  # half an item
    ])
    def test_bad_input_is_rejected(self, fake_db, name, category, price, stock):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            product_operations.add_products(name, category, price, stock)

        cursor.execute.assert_not_called()

    def test_database_error_undoes_everything(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None
        # name check works, INSERT fails
        cursor.execute.side_effect = [None, Error(msg="Lost connection", errno=2013)]

        with pytest.raises(Error):
            product_operations.add_products("Mouse", "Electronics", 29.99, 10)

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()


class TestUpdateProduct:
    def test_updates_product(self, fake_db):
        connection, cursor = fake_db
        # product exists, name is free
        cursor.fetchone.side_effect = [(1,), None]

        assert product_operations.update_product(1, "Gaming Mouse", "Electronics", 39.99, 7) is True

        assert sent_values(cursor) == ("Gaming Mouse", "Electronics", Decimal("39.99"), 7, 1)
        connection.commit.assert_called_once()

    def test_product_not_found(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        with pytest.raises(ValueError, match="Product not found"):
            product_operations.update_product(99, "Mouse", "Electronics", 9.99, 1)

        connection.commit.assert_not_called()

    def test_name_used_by_another_product(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.side_effect = [(1,), (2,)]  # product 2 already has the name

        with pytest.raises(ValueError, match="already named"):
            product_operations.update_product(1, "Keyboard", "Electronics", 9.99, 1)

        connection.commit.assert_not_called()

    def test_bad_price_is_rejected(self, fake_db):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            product_operations.update_product(1, "Mouse", "Electronics", 0, 1)

        cursor.execute.assert_not_called()


class TestDeleteProduct:
    def test_deletes_product(self, fake_db):
        connection, cursor = fake_db
        cursor.rowcount = 1  # 1 row deleted

        assert product_operations.delete_product(1) is True
        connection.commit.assert_called_once()

    def test_product_not_found(self, fake_db):
        connection, cursor = fake_db
        cursor.rowcount = 0  # nothing deleted

        assert product_operations.delete_product(999) is False

    def test_product_in_an_order_gives_a_clear_message(self, fake_db):
        connection, cursor = fake_db
        cursor.execute.side_effect = IntegrityError(msg="foreign key", errno=1451)

        with pytest.raises(ValueError, match="part of an existing order"):
            product_operations.delete_product(1)

        connection.rollback.assert_called_once()

    @pytest.mark.parametrize("bad_id", [0, -1, "abc", None])
    def test_bad_id_is_rejected(self, fake_db, bad_id):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            product_operations.delete_product(bad_id)

        cursor.execute.assert_not_called()
