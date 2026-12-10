import os

import mysql.connector
from dotenv import load_dotenv

# reads MySQL_HOST, MySQL_USER, MySQL_PASSWORD and MySQL_DATABASE from .env
load_dotenv()


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MySQL_HOST"),
        user=os.getenv("MySQL_USER"),
        password=os.getenv("MySQL_PASSWORD"),
        database=os.getenv("MySQL_DATABASE"),
        use_pure=True,  # without this it crashed on Windows (DLL error)
    )
