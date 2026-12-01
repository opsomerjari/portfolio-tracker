# Portfolio Tracker

This is a Python project I made for keeping track of my stock and ETF transactions. You can store your purchases and sales in a SQLite database.

For every transaction, the program stores information such as the ticker, price, quantity, broker fee and Belgian stock exchange tax (TOB). This makes it easier to keep track of your investments and see what you currently own.

**Status:** Work in progress (V3R501, Programming in Python).

## What can the program do?

**Currently implemented:**
- Store instruments with their ticker and name.
- Store buy and sell transactions in a SQLite database.
- Check if you have enough units before selling.
- Display all instruments and the number of units you currently own.

**Still planned:**
- Add, edit and delete transactions through a menu.
- Export a CSV file with an overview of the portfolio, including the number of units, average purchase price and total invested amount.
- Export a CSV file showing broker fees and TOB per year.

## Getting started

You need Python 3.8 or newer to run this project.

1. Clone the repository and open the project folder:

   ```bash
   git clone https://github.com/opsomerjari/portfolio-tracker.git
   cd portfolio-tracker
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   On Windows PowerShell:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   On macOS or Linux:

   ```bash
   source .venv/bin/activate
   ```

3. Install the required packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your settings file by copying the example file:

   ```bash
   copy settings.example.json settings.json
   ```

   On macOS or Linux, use:

   ```bash
   cp settings.example.json settings.json
   ```

5. Start the program from the project folder:

   ```bash
   python main.py
   ```

## Database settings

The `settings.json` file contains the location of the SQLite database.

For example:

```json
{
    "database": "portfolio.db"
}
```

A few things to know:
- When you use a relative path, the database file is created in the folder from which you run `main.py`.
- When the database does not exist yet, the program creates it automatically with empty tables.
- A sample database is also available on Toledo. You can put this file in the project folder and change the database setting to its filename.

The `settings.json` file and database files (`*.db`) are not included in the GitHub repo.

## Tests

Run the tests with `python -m pytest`.

## Project structure

The project currently has the following structure:

```text
portfolio-tracker/
├── portfolio_tracker/
│   ├── __init__.py
│   └── database.py          Handles the database connection and SQL queries
├── main.py                  Starts the application and reads the settings
├── settings.example.json    Example settings file
├── requirements.txt         Required Python packages
└── README.md
```