# run this once to make an admin account: python create_admin.py

from getpass import getpass

import mysql.connector

from auth import create_admin

username = input("Admin username: ")
password = getpass("Admin password (min 8 characters): ")

try:
    create_admin(username, password)
    print("Admin created!")
except ValueError as error:
    print(f"Not created: {error}")
except mysql.connector.Error as error:
    print(f"Database error: {error}")
