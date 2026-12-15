"""The menu of the portfolio tracker: all input() and print(), no SQL."""

from datetime import date

from portfolio_tracker.database import (
    DuplicateTickerError,
    InstrumentNotFoundError,
    InsufficientQuantityError,
    TradeNotFoundError,
)
from portfolio_tracker.reports import export_csv, portfolio_overview

MENU = """
1. Add an instrument
2. Add an order (buy/sell)
3. Show my portfolio
4. Show the trades for a specific instrument
5. Delete a trade
6. Export current portfolio to a CSV file
7. Edit a trade
0. Quit program
"""

DEFAULT_CSV = "portfolio.csv"


# ------------------ asking for input ------------------

def ask_text(prompt):
    """Ask until the user types something that is not empty."""

    while True:
        text = input(prompt).strip()

        if text:
            return text

        print("This cannot be empty.")


def ask_whole_number(prompt):
    """Ask until the user types a whole number greater than 0."""

    while True:
        try:
            number = int(input(prompt))

        except ValueError:
            print("Please type a whole number, for example 3.")
            continue

        if number > 0:
            return number

        print("The number must be greater than 0.")


def ask_amount(prompt, zero_allowed):
    """Ask until the user types an amount in euro, like 120.50 or 120,50."""

    while True:
        # Belgian users type a comma, Python wants a point
        text = input(prompt).strip().replace(",", ".")

        try:
            amount = float(text)

        except ValueError:
            print("Please type an amount, for example 120.50.")
            continue

        if amount > 0 or (zero_allowed and amount == 0):
            return amount

        if zero_allowed:
            print("The amount cannot be negative.")
        else:
            print("The amount must be greater than 0.")


def ask_side():
    """Ask until the user chooses buy or sell, and return 'BUY' or 'SELL'."""

    # The database only accepts 'BUY' and 'SELL', so every way
    # of typing it is translated here
    options = {"b": "BUY", "buy": "BUY", "s": "SELL", "sell": "SELL"}

    while True:
        side = input("Buy or sell (b/s): ").strip().lower()

        if side in options:
            return options[side]

        print("Please type b for buy or s for sell.")


def ask_day():
    """Ask for a date; an empty answer means today."""

    while True:
        text = input("Date (YYYY-MM-DD, empty for today): ").strip()

        if not text:
            return date.today()

        try:
            day = date.fromisoformat(text)

        except ValueError:
            print("Please type a date like 2026-11-02.")
            continue

        if day <= date.today():
            return day

        print("The date cannot be in the future.")


def ask_instrument(log):
    """Ask for a ticker and return the instrument, or None if it does not exist."""

    ticker = ask_text("Ticker: ")

    try:
        return log.get_instrument_by_ticker(ticker)

    except InstrumentNotFoundError as e:
        print(e)
        return None


# ------------------ the menu options ------------------

def add_instrument(log):
    """Menu option 1: add a new ETF or share."""

    ticker = ask_text("Ticker: ")
    name = ask_text("Name: ")

    try:
        instrument = log.add_instrument(ticker, name)
        print(f"Added {instrument.ticker} ({instrument.name}).")

    except DuplicateTickerError as e:
        print(e)


def add_order(log):
    """Menu option 2: add a buy or sell order of an existing instrument."""

    instrument = ask_instrument(log)

    if instrument is None:
        return

    side = ask_side()
    quantity = ask_whole_number("Quantity: ")

    # Check this now, so the user does not type everything else for nothing
    if side == "SELL":
        held = log.quantity_held(instrument.id)

        if quantity > held:
            print(f"Cannot sell {quantity}: only {held} held.")
            return

    price = ask_amount("Price per unit (EUR): ", zero_allowed=False)
    broker_fee = ask_amount("Broker fee (EUR): ", zero_allowed=True)
    tax = ask_amount("Stock exchange tax / TOB (EUR): ", zero_allowed=True)
    broker = ask_text("Broker: ")
    day = ask_day()

    try:
        trade = log.add_trade(instrument.id, side, quantity, price,
                              broker_fee, tax, broker, day)
        print(f"Saved: {trade.side} {trade.quantity} {instrument.ticker}, "
              f"total EUR {trade.total():.2f}.")

    except InsufficientQuantityError as e:
        print(e)


def show_portfolio(log):
    """Menu option 3: print every instrument that is still held."""

    overview = portfolio_overview(log)

    if not overview:
        print("Your portfolio is empty.")
        return

    print(f"{'Ticker':<8} {'Units':>6} {'Avg price':>10} {'Invested':>10}  Name")

    for row in overview:
        print(f"{row['ticker']:<8} {row['units held']:>6} "
              f"{row['average price']:>10.2f} {row['invested']:>10.2f}  {row['name']}")

    total = sum([row["invested"] for row in overview])
    print(f"Total invested: EUR {total:.2f}")


def show_trades(log):
    """Menu option 4: print all trades of one instrument."""

    instrument = ask_instrument(log)

    if instrument is None:
        return

    trades = log.trades_for(instrument.id)

    if not trades:
        print(f"There are no trades for {instrument.ticker} yet.")
        return

    print(f"Trades for {instrument.ticker} ({instrument.name}):")
    print(f"{'Id':>4}  {'Date':<10}  {'Side':<4} {'Units':>6} {'Price':>9} "
          f"{'Fee':>6} {'TOB':>6} {'Total':>10}  Broker")

    for trade in trades:
        print(f"{trade.id:>4}  {trade.day}  {trade.side:<4} {trade.quantity:>6} "
              f"{trade.price:>9.2f} {trade.broker_fee:>6.2f} {trade.tax:>6.2f} "
              f"{trade.total():>10.2f}  {trade.broker}")

    print(f"Units held: {log.quantity_held(instrument.id)}")


def delete_trade(log):
    """Menu option 5: delete one trade, after the user confirms it."""

    print("Tip: option 4 shows the id of every trade.")
    trade_id = ask_whole_number("Id of the trade to delete: ")

    answer = input(f"Delete trade {trade_id}? (y/n): ").strip().lower()

    if answer != "y":
        print("Nothing deleted.")
        return

    try:
        trade = log.delete_trade(trade_id)
        print(f"Deleted: {trade.side} {trade.quantity} on {trade.day}.")

    except (TradeNotFoundError, InsufficientQuantityError) as e:
        print(e)


def export_portfolio(log):
    """Menu option 6: write the portfolio overview to a CSV file."""

    filename = input(f"File name (empty for {DEFAULT_CSV}): ").strip()
    filename = filename or DEFAULT_CSV

    if not filename.lower().endswith(".csv"):
        filename = filename + ".csv"

    try:
        export_csv(portfolio_overview(log), filename)
        print(f"Portfolio exported to {filename}.")

    # For example: the file is still open in Excel
    except OSError as e:
        print(f"Cannot write {filename}: {e}")


def edit_trade(log):
    """Menu option 7: change the price, costs, broker and date of a trade."""

    print("Tip: option 4 shows the id of every trade.")
    trade_id = ask_whole_number("Id of the trade to edit: ")

    # Look the trade up first, so the user does not type everything for nothing
    try:
        trade = log.get_trade(trade_id)

    except TradeNotFoundError as e:
        print(e)
        return

    print(f"Now: {trade.side} {trade.quantity} on {trade.day}, "
          f"price {trade.price:.2f}, fee {trade.broker_fee:.2f}, "
          f"TOB {trade.tax:.2f}, broker {trade.broker}.")
    print("Type the new values. Side and quantity stay the same.")

    price = ask_amount("Price per unit (EUR): ", zero_allowed=False)
    broker_fee = ask_amount("Broker fee (EUR): ", zero_allowed=True)
    tax = ask_amount("Stock exchange tax / TOB (EUR): ", zero_allowed=True)
    broker = ask_text("Broker: ")
    day = ask_day()

    try:
        log.update_trade(trade_id, price, broker_fee, tax, broker, day)
        print(f"Trade {trade_id} is updated.")

    except TradeNotFoundError as e:
        print(e)


# ------------------ the main loop ------------------

def run_menu(log):
    """Show the menu and carry out the user's choice, until the user quits."""

    while True:
        print(MENU)
        choice = input("Your choice: ").strip()

        if choice == "0":
            print("Goodbye.")
            break
        elif choice == "1":
            add_instrument(log)
        elif choice == "2":
            add_order(log)
        elif choice == "3":
            show_portfolio(log)
        elif choice == "4":
            show_trades(log)
        elif choice == "5":
            delete_trade(log)
        elif choice == "6":
            export_portfolio(log)
        elif choice == "7":
            edit_trade(log)
        else:
            print("Unknown choice, please type a number from the menu.")
