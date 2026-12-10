from auth import hash_password, verify_password
from database import get_connection

# the PIN hash is stored in app_settings under this key
PIN_KEY = "product_edit_pin_hash"


def check_pin_format(pin):
    if not isinstance(pin, str) or len(pin) != 4 or not pin.isdigit() or not pin.isascii():
        raise ValueError("PIN must contain exactly four digits (0-9).")


def get_saved_pin_hash(cursor):
    cursor.execute("SELECT SettingValue FROM app_settings WHERE SettingKey = %s", (PIN_KEY,))
    row = cursor.fetchone()
    if row is None:
        return None
    return row[0]


def is_pin_configured():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        return get_saved_pin_hash(cursor) is not None
    finally:
        cursor.close()
        connection.close()


def verify_pin(pin):
    check_pin_format(pin)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        saved = get_saved_pin_hash(cursor)
        if saved is None:
            return False
        return verify_password(pin, saved)
    finally:
        cursor.close()
        connection.close()


def set_initial_pin(pin):
    check_pin_format(pin)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        if get_saved_pin_hash(cursor) is not None:
            raise ValueError("A PIN is already configured. Use Change PIN instead.")

        cursor.execute(
            "INSERT INTO app_settings (SettingKey, SettingValue) VALUES (%s, %s)",
            (PIN_KEY, hash_password(pin))
        )
        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def change_pin(current_pin, new_pin):
    check_pin_format(current_pin)
    check_pin_format(new_pin)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        saved = get_saved_pin_hash(cursor)
        if saved is None or not verify_password(current_pin, saved):
            raise ValueError("The current PIN is incorrect.")

        cursor.execute(
            "UPDATE app_settings SET SettingValue = %s WHERE SettingKey = %s",
            (hash_password(new_pin), PIN_KEY)
        )
        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
