# tests for the edit PIN (fake database)

from unittest.mock import MagicMock, patch

import pytest

import pin_security
from auth import hash_password, verify_password


@pytest.fixture
def fake_db():
    connection = MagicMock()
    cursor = MagicMock()
    connection.cursor.return_value = cursor

    with patch("pin_security.get_connection", return_value=connection):
        yield connection, cursor


class TestPinFormat:
    @pytest.mark.parametrize("pin", ["1234", "0000", "0427"])
    def test_good_pins(self, pin):
        pin_security.check_pin_format(pin)  # no error = good

    @pytest.mark.parametrize("pin", ["123", "12345", "abcd", "12 4", "", None, 1234])
    def test_bad_pins(self, pin):
        with pytest.raises(ValueError, match="exactly four digits"):
            pin_security.check_pin_format(pin)


class TestIsPinConfigured:
    def test_pin_is_set(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = ("some hash",)

        assert pin_security.is_pin_configured() is True

    def test_pin_is_not_set(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        assert pin_security.is_pin_configured() is False


class TestVerifyPin:
    def test_correct_pin(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (hash_password("1234"),)

        assert pin_security.verify_pin("1234") is True

    def test_wrong_pin(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (hash_password("1234"),)

        assert pin_security.verify_pin("0000") is False

    def test_no_pin_set_yet(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None

        assert pin_security.verify_pin("1234") is False

    def test_bad_format_never_asks_the_database(self, fake_db):
        connection, cursor = fake_db

        with pytest.raises(ValueError):
            pin_security.verify_pin("12")

        cursor.execute.assert_not_called()


class TestSetAndChangePin:
    def test_set_first_pin(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = None  # no PIN yet

        assert pin_security.set_initial_pin("1234") is True

        saved_hash = cursor.execute.call_args.args[1][1]
        assert "1234" not in saved_hash
        assert verify_password("1234", saved_hash)
        connection.commit.assert_called_once()

    def test_cannot_set_a_second_first_pin(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = ("existing hash",)

        with pytest.raises(ValueError, match="already configured"):
            pin_security.set_initial_pin("1234")

        connection.commit.assert_not_called()

    def test_change_pin(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (hash_password("1234"),)

        assert pin_security.change_pin("1234", "5678") is True

        new_hash = cursor.execute.call_args.args[1][0]
        assert verify_password("5678", new_hash)
        connection.commit.assert_called_once()

    def test_change_pin_with_wrong_current_pin(self, fake_db):
        connection, cursor = fake_db
        cursor.fetchone.return_value = (hash_password("1234"),)

        with pytest.raises(ValueError, match="current PIN is incorrect"):
            pin_security.change_pin("0000", "5678")

        connection.commit.assert_not_called()
