# Software Development – Week 6 Progress Report

**Group Members:**
1. Haroon Afridi
2. Pradeep Sapkota
3. Poshan Oli
4. Lamyae Echaoui

**Week:** Week 6  
**Topic:** Software Security, Database Reliability, Testing and Code Quality

---

### 1. Introduction

During Week 6, the project was reviewed with a focus on software security, database reliability, input validation, testing, dependency management and project documentation.

The purpose was to evaluate the existing implementation and identify areas that could be improved without unnecessarily changing working functionality.

### 2. Security and Database Operations

The existing application was reviewed for secure database operations.

The reviewed code uses parameterized SQL queries to pass user inputs to database operations. This helps protect against SQL injection.

Input validation is implemented in a separate validation module. The database also uses primary keys, foreign keys, unique indexes and check constraints to maintain data integrity.

### 3. Database Reliability

The database operation modules were reviewed for transaction handling and resource management.

The order and stock operations use database transactions with commit and rollback handling. Product and order operations also use parameterized queries.

The order creation process checks available stock and uses row locking to help prevent conflicting stock updates.

Database connections and cursors are closed using cleanup logic.

### 4. Environment Configuration

The database connection module loads configuration using Python-dotenv.

The MySQL password is read from the `MYSQL_PASSWORD` environment variable rather than being directly written into the Python source code.

The `.gitignore` file was updated to exclude:

- Environment files
- Virtual environments
- Python cache files
- Pytest cache
- Ruff cache

The project was checked to confirm that `.env` was not tracked by Git.

### 5. Testing and Code Quality

The automated test suite was executed after reviewing the changes.

**Pytest result:**
```text
108 passed
```

**Ruff result:**
```text
All checks passed!
```

The dependency environment was also checked:

```text
No broken requirements found.
```

These results confirm that the current automated tests pass and that Ruff reports no linting issues.

### 6. Database Schema Review

The live MySQL database was reviewed and its five main tables were identified:

- customer
- product
- orders
- orderitem
- payment

The review identified differences between the live database and the older `Ecommerce.sql` script, including the orders table name and some sample status and payment values.

The existing SQL setup script therefore requires alignment with the live application schema before it can be considered a reliable fresh-installation script.

The working database was not modified during this review.

### 7. Project Documentation

The README was reviewed for outdated information and inconsistencies.

The required documentation updates include:

- Correcting the PowerShell virtual environment activation command.
- Updating the test count from 28 to 108.
- Adding Ruff to the documented code-quality checks.
- Correcting the project folder structure.
- Including the Week 5 and Week 6 progress reports.
- Clarifying the database setup limitation.

### 8. Version Control

The updated `.gitignore` and stock operation changes were committed and pushed to the project's own GitHub repository.

The final Git status confirmed:

```text
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```


### 10. Conclusion

Week 6 focused on reviewing the security, reliability and maintainability of the Online Store Management System.

The application passed all 108 automated tests, and Ruff reported no code-quality issues. The database operations, validation, transaction handling and environment configuration were also reviewed.

The review identified a mismatch between the existing SQL setup script and the live database schema. This has been documented as remaining work rather than changing the working database.

Overall, the project has a tested application codebase, documented database operations and improved development configuration.
