import hashlib
import hmac
import secrets

from database import get_connection

ROUNDS = 600_000
MIN_PASSWORD_LENGTH = 8


# Passwords are saved as "salt$hash", never the real password.
# pin_security.py uses these two functions for the PIN too.

def hash_password(password):
    salt = secrets.token_hex(16)  # random for every password
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ROUNDS)
    return salt + "$" + hashed.hex()


def verify_password(password, saved):
    if not isinstance(saved, str) or saved.count("$") != 1:
        return False

    salt, saved_hash = saved.split("$")
    try:
        new_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ROUNDS)
    except ValueError:
        return False

    return hmac.compare_digest(new_hash.hex(), saved_hash)


def check_login(username, password):
    if not isinstance(username, str) or not isinstance(password, str):
        return False
    if username.strip() == "" or password == "":
        return False

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT PasswordHash FROM Admin WHERE Username = %s",
            (username.strip(),)
        )
        row = cursor.fetchone()

        if row is None:
            return False

        return verify_password(password, row[0])

    finally:
        cursor.close()
        connection.close()


def create_admin(username, password):
    if not isinstance(username, str) or username.strip() == "":
        raise ValueError("Username cannot be empty.")
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError("Password must be at least 8 characters.")

    username = username.strip()

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT AdminID FROM Admin WHERE Username = %s", (username,))
        if cursor.fetchone() is not None:
            raise ValueError("That username is already taken.")

        cursor.execute(
            "INSERT INTO Admin (Username, PasswordHash) VALUES (%s, %s)",
            (username, hash_password(password))
        )
        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
