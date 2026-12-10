# tests for login and password hashing (fake database)

from unittest.mock import MagicMock, patch

import pytest
from mysql.connector import Error

import auth


@pytest.fixture
def fake_db():
    connection = MagicMock()
    cursor = MagicMock()
    connection.cursor.return_value = cursor

    with patch("auth.get_connection", return_value=connection):
        yield connection, cursor


class TestPasswordHashing:
    def test_correct_password(self):
        saved = auth.hash_password("secret123")
        assert auth.verify_password("secret123", saved) is True

    def test_wrong_password(self):
        saved = auth.hash_password("secret123")
        assert auth.verify_password("wrong", saved) is False

    def test_same_password_gives_different_hashes(self):
        # different salt every time
        assert auth.hash_password("secret123") != auth.hash_password("secret123")

    def test_password_is_not_saved_as_plain_text(self):
        assert "secret123" not in auth.hash_password("secret123")

    @pytest.mark.parametrize("broken", ["not-a-hash", "", None, "zz$zz"])
    def test_broken_saved_value_never_matches(self, broken):
        assert auth.verify_password("secret123", broken) is False


class TestCheckLogin:
    def test_correct_login(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (auth.hash_password("secret123"),)

        assert auth.check_login("admin", "secret123") is True
        connection.close.assert_called_once()

    def test_username_spaces_are_removed(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (auth.hash_password("secret123"),)

        auth.check_login("  admin ", "secret123")

        assert cursor.execute.call_args.args[1] == ("admin",)

    def test_wrong_password(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (auth.hash_password("secret123"),)

        assert auth.check_login("admin", "wrong") is False

    def test_unknown_user(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        assert auth.check_login("ghost", "secret123") is False

    @pytest.mark.parametrize("username, password", [
        ("", "secret123"),
        ("   ", "secret123"),
        (None, "secret123"),
        ("admin", ""),
    ])
    def test_empty_input_never_asks_the_database(self, fake_db, username, password):
        connection, cursor = fake_db

        assert auth.check_login(username, password) is False

        cursor.execute.assert_not_called()

    def test_sql_injection_is_sent_as_data(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None
        evil = "admin' OR '1'='1"

        assert auth.check_login(evil, "x") is False

        sql = cursor.execute.call_args.args[0]
        assert "OR" not in sql

    def test_database_error_still_closes_the_connection(self, fake_db):
        connection, cursor = fake_db
        cursor.execute.side_effect = Error(msg="Lost connection", errno=2013)

        with pytest.raises(Error):
            auth.check_login("admin", "secret123")

        connection.close.assert_called_once()


class TestCreateAdmin:
    def test_creates_admin(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None  # username is free

        assert auth.create_admin("admin", "secret123") is True

        username, saved = cursor.execute.call_args.args[1]
        assert username == "admin"
        assert auth.verify_password("secret123", saved)
        connection.commit.assert_called_once()

    def test_username_taken(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (1,)

        with pytest.raises(ValueError, match="already taken"):
            auth.create_admin("admin", "secret123")

    @pytest.mark.parametrize("username, password", [
        ("", "secret123"),  # empty username
        ("admin", "short"),  # password too short
    ])
    def test_bad_input_is_rejected(self, fake_db, username, password):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            auth.create_admin(username, password)

        cursor.execute.assert_not_called()
