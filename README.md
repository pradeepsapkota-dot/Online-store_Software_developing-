# Online Store Management System

## 1. Project Overview

The Online Store Management System is a Python application developed to help store administrators manage products, stock, customers, orders and payments.

The application uses Streamlit for its user interface and MySQL for database management.

## 2. Main Features

- **Product Management:** View, search, add and delete products.
- **Stock Management:** Increase stock quantities for existing products.
- **Order Management:** Create orders, view order details, update order status and delete eligible unpaid orders.
- **Payment Management:** Record payments and view payment details.
- **Data Validation:** Validate user input before processing operations.
- **Database Transactions:** Use commit and rollback to maintain database consistency.
- **Error Handling:** Handle database and application errors.

## 3. Technologies Used

- Python
- Streamlit
- MySQL
- MySQL Connector/Python
- Python-dotenv
- Pytest
- Ruff
- Git and GitHub

## 4. Project Structure

```text
python_mysql/
│
├── ApplicationScreenshots/
│
├── Database/
│   └── Ecommerce.sql
│
├── ProjectDocumentation/
│   ├── Daily Progress.md
│   ├── Project Plan.md
│   ├── Week 1 Detailed Progress Report.md
│   ├── Week 2 Detailed Progress Report.md
│   ├── Week 3 Detailed Progress Report.md
│   ├── Week 4 Detailed Progress Report.md
│   ├── Week 5 Detailed Progress Report.md
│   └── Week 6 Detailed Progress Report.md
│
├── tests/
│   ├── test_order_operations.py
│   ├── test_product_operations.py
│   ├── test_stock_operations.py
│   └── test_validation.py
│
├── app.py
├── database.py
├── main.py
├── order_operations.py
├── product_operations.py
├── stock_operations.py
├── validation.py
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
pip install -r requirements.txt
```

### Step 4: Configure the database

The application connects to the `ecommerce_storedb` MySQL database.

The database must contain these five tables:

- **customer:** Stores customer information.
- **product:** Stores product details and stock quantities.
- **orders:** Stores customer orders and their status.
- **orderitem:** Stores products and quantities included in each order.
- **payment:** Stores payment information.

**Database setup note:** The current `Database/Ecommerce.sql` script has not yet been verified as compatible with the live application schema. It should be updated and tested before being used to create a fresh database.

### Step 5: Configure the database password

Create a `.env` file in the project root directory.

Add:

```env
MYSQL_PASSWORD=your_mysql_password
```

Replace the example value with your own MySQL password.

Keep `.env` private and do not upload it to GitHub.

## 6. Run the Application

With the virtual environment activated, execute:

```powershell
python -m streamlit run app.py
```

Streamlit will open the application in your web browser.

## 7. Run Tests

To run the automated tests:

```powershell
python -m pytest -v
```

The latest verified test result is:

**108 passed**

The tests cover order operations, product operations, stock management, input validation and database error handling.

To check code quality using Ruff:

```powershell
ruff check .
```

Latest verified result:

**All checks passed!**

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
