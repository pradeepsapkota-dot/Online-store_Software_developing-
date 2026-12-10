from database import get_connection
from validation import validate_product_id, validate_restock_quantity


def increase_product_stock(product_id, quantity):
    validate_product_id(product_id)
    validate_restock_quantity(quantity)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # adds to the current stock instead of overwriting it
        cursor.execute(
            "UPDATE Product SET StockQuantity = StockQuantity + %s WHERE ProductID = %s",
            (quantity, product_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("Product not found. Stock was not changed.")

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
