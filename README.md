# Online Store Management System

## 1. Project Overview

The Online Store Management System is a Python application that helps store administrators manage products, stock, customers, orders and payments.

The application uses Streamlit for its user interface and MySQL for database management.

## 2. Main Features

- **Admin Login:** Only logged-in administrators can use the application. Passwords are stored as salted hashes, never as plain text.
- **Product Management:** View products (with a category filter and a low-stock warning), search, add, edit (click a product row) and delete products.
- **Edit PIN:** Product edits must be confirmed with a four-digit PIN, stored as a salted hash.
- **Stock Management:** Restock existing products.
- **Order Management:** Create orders, view order details, move orders to the next status (Pending → Processing → Shipped → Delivered) and delete unpaid Pending or Processing orders. Deleting an order puts its products back in stock.
- **Payment Management:** Record payments (Cash, Card, Bank Transfer, Online) and view payment details.
- **Data Validation:** All input is checked before it reaches the database.
- **Database Transactions:** Commit and rollback keep the database consistent.
- **Error Handling:** Users see simple messages; technical details are logged for developers.

## 3. Technologies Used

- Python
- Streamlit
- MySQL
- MySQL Connector/Python
- Python-dotenv
- Pytest
- Git and GitHub

## 4. Project Structure

```text
Online-store_Software_developing-/
│
├── .streamlit/
│   └── config.toml        # keeps the app in light mode (orange theme)
├── ApplicationScreenshots/
├── assets/
│   ├── softech_logo.webp
│   └── theme.css
├── Database/
│   └── Ecommerce.sql
├── ProjectDocumentation/
│
├── tests/
│   ├── test_auth.py
│   ├── test_order_operations.py
│   ├── test_pin_security.py
│   ├── test_product_operations.py
│   ├── test_stock_operations.py
│   └── test_validation.py
│
├── app.py                  # Streamlit user interface only
├── auth.py                 # Admin login (password hashing)
├── create_admin.py         # Run once to create an admin account
├── database.py             # Database connection (reads .env)
├── order_operations.py     # Orders, customers and payments
├── pin_security.py         # Product edit PIN
├── product_operations.py   # Products and categories
├── stock_operations.py     # Restocking
├── validation.py           # Input validation and allowed values
├── requirements.txt
├── README.md
└── .gitignore
```

## 5. Installation and Setup

### Requirements

- Python
- MySQL Server
- MySQL Workbench (recommended)

### Step 1: Download the project

Clone the repository or download the project files and open the project folder in VS Code.

### Step 2: Create a virtual environment

```powershell
python -m venv .venv
```

Activate it using PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```powershell
pip install -r requirement.txt
```

### Step 4: Create the database

1. Open MySQL Workbench.
2. Open `Database/Ecommerce.sql`.
3. Run the whole script. It creates the `ecommerce_storeDB` database, its tables and sample data.

The database contains seven tables:

- **Customer:** Customer information.
- **Product:** Product details and stock quantities.
- **orders:** Customer orders and their status.
- **OrderItem:** Products and quantities in each order.
- **Payment:** Payment information.
- **Admin:** Administrator usernames and hashed passwords.
- **app_settings:** The hashed product-edit PIN.

### Step 5: Configure the database connection

Create a `.env` file in the project root directory:

```env
MySQL_HOST=localhost
MySQL_USER=root
MySQL_PASSWORD=your_mysql_password
MySQL_DATABASE=ecommerce_storeDB
```

Replace `your_mysql_password` with your own MySQL password.

Keep `.env` private and do not upload it to GitHub. It is already listed in `.gitignore`.

### Step 6: Create an admin account

Run this once:

```powershell
python create_admin.py
```

Enter a username and a password (at least 8 characters). The password is hidden while you type.

## 6. Run the Application

With the virtual environment activated, run:

```powershell
python -m streamlit run app.py
```

Streamlit opens the application in your web browser. Log in with the admin account from Step 6.

Before you can edit products, set your four-digit PIN in **Products → Edit PIN**.

## How the Code Is Organised

- `app.py` only shows screens. It never talks to the database directly.
- Every database function follows the same steps: check the input, connect, run the SQL with `%s` placeholders, `commit()` or `rollback()`, and always close the connection.
- If something is wrong, the functions raise `ValueError` with a clear message. `app.py` catches it in `safe_call()` and shows it to the user. Real database errors are written to the terminal for developers, and the user sees a simple message.

## 7. Run Tests

```powershell
python -m pytest -v
```

The latest verified test result is:

**234 passed**

The tests cover admin login, the edit PIN, product operations, order operations, stock management and input validation, including invalid input, SQL injection attempts and database errors. They use mocked database connections, so MySQL does not need to be running.

## 8. Project Documentation

Additional project documents are available in the `ProjectDocumentation` folder:

- Daily Progress
- Project Plan
- Week 1 Detailed Progress Report
- Week 2 Detailed Progress Report
- Week 3 Detailed Progress Report
- Week 4 Detailed Progress Report
- Week 5 Detailed Progress Report
- Week 6 Detailed Progress Report

Application screenshots are available in the `ApplicationScreenshots` folder.

## 9. Project Team

- Haroon Afridi
- Pradeep Sapkota
- Poshan Oli
- Lamyae Echaoui
