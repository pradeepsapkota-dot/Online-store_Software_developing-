import hashlib
import hmac
import secrets

from mysql.connector import Error

from database import get_connection

ITERATIONS = 600_000   # "computational work" - makes guessing slow


def hash_password(password):
    """Turn a password into 'salt$hash' for storing in the database."""
    salt = secrets.token_hex(16)            # random salt, different every time
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()
    return f"{salt}${hashed}"


def verify_password(password, stored):
    """Check a typed password against the stored 'salt$hash'."""
    salt, hashed = stored.split("$")
    new_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()
    return hmac.compare_digest(new_hash, hashed)


def check_login(username, password):
    """Return True if username and password are correct."""
    if not username or not password:
        return False

    connection = get_connection()
    if connection is None:
        return False

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT PasswordHash FROM Admin WHERE Username = %s",
            (username.strip(),)
        )
        row = cursor.fetchone()
        if row is None:
            return False
        return verify_password(password, row[0])

    except Error as e:
        print(f"Login error: {e}")       # details for you, not the user
        return False

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def create_admin(username, password):
    """Add a new admin with a hashed password."""
    connection = get_connection()
    if connection is None:
        return False

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO Admin (Username, PasswordHash) VALUES (%s, %s)",
            (username.strip(), hash_password(password))
        )
        connection.commit()
        return True

    except Error as e:
        print(f"Error creating admin: {e}")
        connection.rollback()
        return False

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()