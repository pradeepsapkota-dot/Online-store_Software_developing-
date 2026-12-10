from mysql.connector import IntegrityError

from database import get_connection
from validation import validate_product, validate_product_id, validate_search_keyword

# MySQL gives this error number when the product is still used in OrderItem
ROW_IS_USED_ELSEWHERE = 1451


def get_all_products():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT ProductID, Name, Category, Price, StockQuantity "
            "FROM Product ORDER BY ProductID"
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_categories():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT DISTINCT Category FROM Product "
            "WHERE Category IS NOT NULL AND Category <> '' "
            "ORDER BY Category"
        )
        rows = cursor.fetchall()

        # rows look like [('Electronics',), ('Home',)]
        categories = []
        for row in rows:
            categories.append(row[0])
        return categories

    finally:
        cursor.close()
        connection.close()


def search_products(keyword):
    keyword = validate_search_keyword(keyword)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        pattern = "%" + keyword + "%"
        cursor.execute(
            "SELECT ProductID, Name, Category, Price, StockQuantity FROM Product "
            "WHERE Name LIKE %s OR Category LIKE %s ORDER BY ProductID",
            (pattern, pattern)
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_product_by_id(product_id):
    validate_product_id(product_id)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT ProductID, Name, Category, Price, StockQuantity "
            "FROM Product WHERE ProductID = %s",
            (product_id,)
        )
        return cursor.fetchone()  # None if not found

    finally:
        cursor.close()
        connection.close()


def add_products(name, category, price, stock):
    name, category, price, stock = validate_product(name, category, price, stock)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # check the name first, LOWER so "mouse" and "Mouse" count as the same
        cursor.execute(
            "SELECT ProductID FROM Product WHERE LOWER(Name) = LOWER(%s)",
            (name,)
        )
        if cursor.fetchone() is not None:
            raise ValueError(f"A product named '{name}' already exists.")

        cursor.execute(
            "INSERT INTO Product (Name, Category, Price, StockQuantity) "
            "VALUES (%s, %s, %s, %s)",
            (name, category, price, stock)
        )
        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def update_product(product_id, name, category, price, stock):
    # the PIN is checked in app.py before this is called
    validate_product_id(product_id)
    name, category, price, stock = validate_product(name, category, price, stock)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT ProductID FROM Product WHERE ProductID = %s", (product_id,))
        if cursor.fetchone() is None:
            raise ValueError("Product not found.")

        # keeping the same name is ok, but not a name another product has
        cursor.execute(
            "SELECT ProductID FROM Product WHERE LOWER(Name) = LOWER(%s) AND ProductID <> %s",
            (name, product_id)
        )
        if cursor.fetchone() is not None:
            raise ValueError(f"Another product is already named '{name}'.")

        cursor.execute(
            "UPDATE Product SET Name = %s, Category = %s, Price = %s, StockQuantity = %s "
            "WHERE ProductID = %s",
            (name, category, price, stock, product_id)
        )
        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def delete_product(product_id):
    validate_product_id(product_id)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("DELETE FROM Product WHERE ProductID = %s", (product_id,))
        connection.commit()
        return cursor.rowcount > 0

    except IntegrityError as error:
        connection.rollback()
        if error.errno == ROW_IS_USED_ELSEWHERE:
            raise ValueError("This product is part of an existing order and cannot be deleted.")
        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
