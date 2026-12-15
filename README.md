# Portfolio Tracker

This is a Python project I made to keep track of my stock and ETF transactions. You can save your purchases and sales in a SQLite database.

For each transaction, the program saves information like the ticker, price, quantity, broker fee and Belgian stock exchange tax (TOB). This way I can see what I have bought and sold, how many units I currently own and what I paid for them.

**Status:** Course project for V3R501, Programming in Python (VIVES).

![Portfolio Tracker demo: selling too much is refused, portfolio overview and editing a trade](docs/demo.gif)

## Demo

The full demo video (about 3.5 minutes) shows a fresh clone, the tests and every menu option, including what happens with wrong input:

https://github.com/user-attachments/assets/ee879d4b-0c6a-4d08-b29b-f102ba04c5ec

## What can the program do?

- Add instruments (ETFs or shares) with a ticker and name.
- Add buy and sell orders, with price, broker fee, TOB, broker and date.
- Check if I have enough units before selling.
- Show my portfolio: units held, average purchase price (costs included) and invested amount.
- Show all trades of one instrument.
- Edit the price, costs, broker and date of a trade.
- Delete a trade.
- Export the current portfolio to a CSV file.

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

   In the Spyder console, use `%run main.py` instead.

## How to use it

When the program starts, you see this menu:

```text
1. Add an instrument
2. Add an order (buy/sell)
3. Show my portfolio
4. Show the trades for a specific instrument
5. Delete a trade
6. Export current portfolio to a CSV file
7. Edit a trade
0. Quit program
```

Type the number of an option and press Enter. A few things to know:
- Add an instrument (option 1) before you add an order for it.
- Amounts can be typed with a point or a comma: `120.50` and `120,50` both work.
- Leave the date empty to use today's date.
- Option 4 shows the id of every trade. You need that id to delete a trade (option 5) or to edit it (option 7).
- Option 6 asks for a file name. Leave it empty to write `portfolio.csv` in the folder where you run `main.py`.
- Option 7 changes the price, costs, broker and date of a trade. To change buy/sell or the quantity, delete the trade (option 5) and add it again.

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

## Database structure

The database has two tables. One instrument can have many trades.

```text
instrument
  id          INTEGER  primary key
  ticker      TEXT     unique, stored in capitals (for example WEBN)
  name        TEXT

trade
  id             INTEGER  primary key
  instrument_id  INTEGER  refers to instrument (id)
  day            TEXT     date as YYYY-MM-DD
  side           TEXT     'BUY' or 'SELL'
  quantity       INTEGER  whole units, greater than 0
  price          REAL     price per unit in EUR, greater than 0
  broker_fee     REAL     in EUR, 0 or more
  tax            REAL     stock exchange tax (TOB) in EUR, 0 or more
  broker         TEXT     for example MeDirect
```

The tables are created by the program itself (see `SCHEMA` in `portfolio_tracker/database.py`), so the database can always be made again.

## Tests

The project uses pytest to run the tests. It is installed together with the other packages from `requirements.txt`.

To run the tests, make sure your virtual environment is active and use this command from the project folder:

```bash
python -m pytest
```

Use `python -m pytest` instead of just `pytest`. This makes sure Python can find the `portfolio_tracker` package.

The tests use a temporary database in memory, and the CSV test writes to a temporary folder (`tmp_path`). This means that my own database and files are not changed when running the tests.

The tests currently check:
- If an instrument can be added and read again, with its ticker in capitals.
- If the number of units held is calculated correctly (bought units minus sold units).
- If selling more units than you own is refused.
- If deleting a buy that was partly sold is refused.
- If the average price in the portfolio overview includes the broker fee and TOB.
- If an updated trade has the new values, and keeps its side and quantity.
- If updating a trade that does not exist is refused.
- If the CSV export writes a header and one row per instrument.

## Project structure

The project has this folder and file structure:

```text
portfolio-tracker/
├── portfolio_tracker/
│   ├── __init__.py
│   ├── cli.py               The menu: all input() and print(), no SQL
│   ├── database.py          Handles the database connection and SQL queries
│   ├── models.py            Contains the Instrument and Trade classes
│   └── reports.py           The portfolio overview and the CSV export
├── tests/
│   └── test_database.py     Tests for the database, the overview and the CSV export
├── docs/
│   └── demo.gif             Short demo of the program (shown at the top of this README)
├── main.py                  Reads the settings, opens the database and starts the menu
├── settings.example.json    Example settings file
├── requirements.txt         Required Python packages
├── .gitignore               Keeps .venv/, settings.json, *.db and *.csv out of Git
└── README.md
```
