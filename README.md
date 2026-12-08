# Portfolio Tracker

This is a Python project I made to keep track of my stock and ETF transactions. You can save your purchases and sales in a SQLite database.

For each transaction, the program saves information like the ticker, price, quantity, broker fee and Belgian stock exchange tax (TOB). This way I can see what I have bought and sold and how many units I currently own.

**Status:** Work in progress (V3R501, Programming in Python).

## What can the program do?

**Already implemented:**
- Add instruments with a ticker and name.
- Save buy and sell transactions in a SQLite database.
- Check if I have enough units before selling.
- Show all instruments and how many units I own.

**Still planned:**
- Add, edit and delete transactions using a menu.
- Export a CSV file with an overview of my portfolio. This will include the number of units, average purchase price and total invested amount.
- Export a CSV file with the broker fees and TOB for each year.

## Getting started

You need Python 3.10 or newer to run this project. The test package (pytest 9) does not install on older Python versions.

1. Clone the repository and go into the project folder:

   ```bash
   git clone https://github.com/opsomerjari/portfolio-tracker.git
   cd portfolio-tracker
   ```

2. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

   On Windows PowerShell, activate it with:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   If PowerShell does not allow you to run the script, use this command first:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```

   This only changes the setting for the current PowerShell window.

   On macOS or Linux, use:

   ```bash
   source .venv/bin/activate
   ```

3. Install the required packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your settings file by copying the example file.

   On Windows:

   ```powershell
   copy settings.example.json settings.json
   ```

   On macOS or Linux:

   ```bash
   cp settings.example.json settings.json
   ```

5. Start the program:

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

Some things to know:
- When you use a relative path, the database file will be created in the folder where you run `main.py`.
- When the database does not exist yet, the program creates it automatically. The tables will be empty at first.
- A sample database is also available on Toledo. You can put it in the project folder and change the database setting to the name of that file.

The `settings.json` file and database files (`*.db`) are not included in the GitHub repository.

## Tests

The project uses pytest to run the tests. It is installed together with the other packages from `requirements.txt`.

To run the tests, make sure your virtual environment is active and use this command from the project folder:

```bash
python -m pytest
```

Use `python -m pytest` instead of just `pytest`. This makes sure Python can find the `portfolio_tracker` package.

The tests use a temporary database in memory. This means that my own database is not changed when running the tests.

The tests currently check:
- If an instrument can be added and read again, with its ticker in capitals.
- If the number of units held is calculated correctly (bought units minus sold units).
- If selling more units than you own is refused.

## Project structure

The project currently has this folder and file structure:

```text
portfolio-tracker/
├── portfolio_tracker/
│   ├── __init__.py
│   ├── database.py          Handles the database connection and SQL queries
│   └── models.py            Contains the Instrument and Trade classes
├── tests/
│   └── test_database.py     Tests for the database
├── main.py                  Starts the program and reads the settings
├── settings.example.json    Example settings file
├── requirements.txt         Required Python packages
├── .gitignore               Keeps .venv/, settings.json and *.db out of Git
└── README.md
```
