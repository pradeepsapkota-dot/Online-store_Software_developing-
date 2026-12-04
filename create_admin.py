from getpass import getpass
from auth import create_admin

username = input("Admin username: ")
password = getpass("Admin password: ")    # typing is hidden
print("Created!" if create_admin(username, password) else "Failed.")
