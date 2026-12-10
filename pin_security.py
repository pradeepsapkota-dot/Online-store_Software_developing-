"""Secure four-digit PIN storage and verification for product editing."""

import hashlib
import hmac
import re
import secrets

from database import get_connection

_SETTING_KEY = "product_edit_pin_hash"
_ITERATIONS = 310_000


def _validate_pin(pin):
    if not isinstance(pin, str) or re.fullmatch(r"[0-9]{4}", pin) is None:
        raise ValueError("PIN must contain exactly four digits (0-9).")
    return pin


def _hash_pin(pin):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", pin.encode("utf-8"), salt, _ITERATIONS
    )
    return f"pbkdf2_sha256${_ITERATIONS}${salt.hex()}${digest.hex()}"


def _verify_hash(pin, stored_hash):
    try:
        algorithm, iterations_text, salt_hex, digest_hex = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (AttributeError, TypeError, ValueError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def _get_stored_hash(cursor, for_update=False):
    query = "SELECT SettingValue FROM app_settings WHERE SettingKey = %s"
    if for_update:
        query += " FOR UPDATE"
    cursor.execute(query, (_SETTING_KEY,))
    row = cursor.fetchone()
    return row[0] if row else None


def is_pin_configured():
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        return _get_stored_hash(cursor) is not None
    finally:
        if cursor:
            cursor.close()
        connection.close()


def set_initial_pin(pin):
    pin = _validate_pin(pin)
    encoded_hash = _hash_pin(pin)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        if _get_stored_hash(cursor, for_update=True) is not None:
            raise ValueError("A PIN is already configured. Use Change PIN instead.")
        cursor.execute(
            "INSERT INTO app_settings (SettingKey, SettingValue) VALUES (%s, %s)",
            (_SETTING_KEY, encoded_hash),
        )
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        connection.close()


def verify_pin(pin):
    pin = _validate_pin(pin)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        stored_hash = _get_stored_hash(cursor)
        return stored_hash is not None and _verify_hash(pin, stored_hash)
    finally:
        if cursor:
            cursor.close()
        connection.close()


def change_pin(current_pin, new_pin):
    current_pin = _validate_pin(current_pin)
    new_pin = _validate_pin(new_pin)
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        stored_hash = _get_stored_hash(cursor, for_update=True)
        if stored_hash is None or not _verify_hash(current_pin, stored_hash):
            raise ValueError("The current PIN is incorrect.")
        cursor.execute(
            "UPDATE app_settings SET SettingValue = %s WHERE SettingKey = %s",
            (_hash_pin(new_pin), _SETTING_KEY),
        )
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        connection.close()
