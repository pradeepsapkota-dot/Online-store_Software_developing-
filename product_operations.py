from database import get_connection
from validation import (
    validate_product,
    validate_product_id,
    validate_search_keyword,
)


def get_all_products():
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT ProductID, Name, Category, Price, StockQuantity
            FROM Product
            ORDER BY ProductID
        """)
        return cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        connection.close()


def search_products(keyword):
    keyword = validate_search_keyword(keyword)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        query = """
            SELECT ProductID, Name, Category, Price, StockQuantity
            FROM Product
            WHERE Name LIKE %s OR Category LIKE %s
        """
        value = f"%{keyword}%"
        cursor.execute(query, (value, value))
        return cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_product_by_id(product_id):
    product_id = validate_product_id(product_id)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT ProductID, Name, Category, Price, StockQuantity
            FROM Product
            WHERE ProductID = %s
        """, (product_id,))
        return cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        connection.close()


def add_products(name, category, price, stock):
    name, category, price, stock = validate_product(name, category, price, stock)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO Product (Name, Category, Price, StockQuantity)
            VALUES (%s, %s, %s, %s)
        """, (name, category, price, stock))
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        connection.close()


def update_product(product_id, name, category, price, stock):
    """Update an existing product. The caller must verify the edit PIN first."""
    product_id = validate_product_id(product_id)
    name, category, price, stock = validate_product(name, category, price, stock)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE Product
            SET Name = %s, Category = %s, Price = %s, StockQuantity = %s
            WHERE ProductID = %s
        """, (name, category, price, stock, product_id))
        updated = cursor.rowcount > 0
        connection.commit()
        return updated
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        connection.close()


def delete_product(product_id):
    product_id = validate_product_id(product_id)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM Product WHERE ProductID = %s", (product_id,))
        deleted = cursor.rowcount > 0
        connection.commit()
        return deleted
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        connection.close()
