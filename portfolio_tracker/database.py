"""Database access for the trade log"""

import sqlite3
from datetime import date

from portfolio_tracker.models import Instrument, Trade

SCHEMA = """
CREATE TABLE IF NOT EXISTS instrument (
    id      INTEGER PRIMARY KEY,
    ticker  TEXT NOT NULL UNIQUE,
    name    TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS trade (
    id             INTEGER PRIMARY KEY,
    instrument_id  INTEGER NOT NULL REFERENCES instrument (id),
    day            TEXT NOT NULL,
    side           TEXT NOT NULL CHECK (side IN ('BUY', 'SELL')),
    quantity       INTEGER NOT NULL CHECK (quantity > 0),
    price          REAL NOT NULL CHECK (price > 0),
    broker_fee     REAL NOT NULL CHECK (broker_fee >= 0),
    tax            REAL NOT NULL CHECK (tax >= 0),
    broker         TEXT NOT NULL
);
"""


class InstrumentNotFoundError(Exception):
    """Raised when an instrument cannot be found."""


class DuplicateTickerError(Exception):
    """Raised when the ticker already exists."""


class InsufficientQuantityError(Exception):
    """Raised when there are not enough units to sell."""


class TradeNotFoundError(Exception):
    """Raised when a trade cannot be found."""


class TradeLog:
    """Class for working with the trade database."""

    def __init__(self, connection):
        """Start the database and create the tables if needed."""

        self._connection = connection

        # Foreign keys are normally disabled in SQLite.
        # So we enable them here.

        self._connection.execute("PRAGMA foreign_keys = ON")

        self._connection.executescript(SCHEMA)

    # ------------------ instruments ------------------

    def add_instrument(self, ticker, name):
        """Add a new instrument to the database."""

        # Write the ticker in capitals without spaces, so 'webn' and ' WEBN'
        # count as the same ticker and UNIQUE can refuse the second one
        ticker = ticker.strip().upper()

        query = """
        INSERT INTO instrument (ticker, name)
        VALUES (?, ?)
        """

        try:
            with self._connection:
                cursor = self._connection.execute(query, (ticker, name))

        except sqlite3.IntegrityError:
            raise DuplicateTickerError(
                f"There is already an instrument {ticker}."
            )

        return Instrument(cursor.lastrowid, ticker, name)

    def get_instrument(self, instrument_id):
        """Get one instrument using its id."""

        query = """
        SELECT id, ticker, name
        FROM instrument
        WHERE id = ?
        """

        row = self._connection.execute(
            query, (instrument_id,)
        ).fetchone()

        if row is None:
            raise InstrumentNotFoundError(
                f"There is no instrument {instrument_id}."
            )

        return Instrument(*row)

    def all_instruments(self):
        """Get all instruments from the database."""

        query = """
        SELECT id, ticker, name
        FROM instrument
        ORDER BY ticker
        """

        rows = self._connection.execute(query).fetchall()

        return [Instrument(*row) for row in rows]

    def get_instrument_by_ticker(self, ticker):
        """Get one instrument using its ticker."""

        # Tickers are stored in capitals (see add_instrument),
        # so 'webn' typed by the user must become 'WEBN' here too
        ticker = ticker.strip().upper()

        query = """
        SELECT id, ticker, name
        FROM instrument
        WHERE ticker = ?
        """

        row = self._connection.execute(
            query, (ticker,)
        ).fetchone()

        if row is None:
            raise InstrumentNotFoundError(
                f"There is no instrument {ticker}."
            )

        return Instrument(*row)

    # ------------------ trades ------------------

    def quantity_held(self, instrument_id):
        """Calculate how many units are currently owned."""

        query = """
            SELECT side, SUM(quantity)
            FROM trade
            WHERE instrument_id = ?
            GROUP BY side
        """

        rows = self._connection.execute(
            query, (instrument_id,)
        ).fetchall()

        # For example {"BUY": 3, "SELL": 1}
        totals = dict(rows)

        # Use get() with 0: an instrument that was never sold has no "SELL" key
        bought = totals.get("BUY", 0)
        sold = totals.get("SELL", 0)

        return bought - sold

    def add_trade(self, instrument_id, side, quantity, price,
                  broker_fee, tax, broker, day=None):
        """Add a buy or sell transaction."""

        # First check if the instrument exists
        self.get_instrument(instrument_id)

        # Check if there are enough units when selling
        if side == "SELL":

            held = self.quantity_held(instrument_id)

            if quantity > held:
                raise InsufficientQuantityError(
                    f"Cannot sell {quantity}: only {held} held."
                )

        # Use today's date when no date was given
        day = day or date.today()

        query = """
            INSERT INTO trade (instrument_id, day, side, quantity, price,
                               broker_fee, tax, broker)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """

        values = (
            instrument_id,
            day.isoformat(),
            side,
            quantity,
            price,
            broker_fee,
            tax,
            broker
        )

        with self._connection:
            cursor = self._connection.execute(query, values)

        return Trade(
            cursor.lastrowid,
            instrument_id,
            day,
            side,
            quantity,
            price,
            broker_fee,
            tax,
            broker
        )

    def trades_for(self, instrument_id):
        """Get all trades for one instrument."""

        query = """
            SELECT id, instrument_id, day, side, quantity, price,
                   broker_fee, tax, broker
            FROM trade
            WHERE instrument_id = ?
            ORDER BY day, id
        """

        rows = self._connection.execute(
            query, (instrument_id,)
        ).fetchall()

        trades = []

        for row in rows:

            trade = Trade(*row)

            # The date is saved as text in SQLite.
            # Convert it back to a date object.

            trade.day = date.fromisoformat(trade.day)

            trades.append(trade)

        return trades

    def delete_trade(self, trade_id):
        """Delete one trade using its id and return the deleted trade."""

        query = """
            SELECT id, instrument_id, day, side, quantity, price,
                   broker_fee, tax, broker
            FROM trade
            WHERE id = ?
        """

        row = self._connection.execute(
            query, (trade_id,)
        ).fetchone()

        if row is None:
            raise TradeNotFoundError(
                f"There is no trade {trade_id}."
            )

        trade = Trade(*row)
        trade.day = date.fromisoformat(trade.day)

        # Deleting a buy must not leave more units sold than bought
        if trade.side == "BUY":

            held = self.quantity_held(trade.instrument_id)

            if trade.quantity > held:
                raise InsufficientQuantityError(
                    f"Cannot delete this buy of {trade.quantity}: "
                    f"only {held} held, the rest was already sold."
                )

        query = """
            DELETE FROM trade
            WHERE id = ?
        """

        with self._connection:
            self._connection.execute(query, (trade_id,))

        return trade

    def get_trade(self, trade_id):
        """Get one trade using its id."""

        query = """
            SELECT id, instrument_id, day, side, quantity, price,
                   broker_fee, tax, broker
            FROM trade
            WHERE id = ?
        """

        row = self._connection.execute(
            query, (trade_id,)
        ).fetchone()

        if row is None:
            raise TradeNotFoundError(
                f"There is no trade {trade_id}."
            )

        trade = Trade(*row)
        trade.day = date.fromisoformat(trade.day)

        return trade

    def update_trade(self, trade_id, price, broker_fee, tax, broker, day):
        """Change the price, costs, broker and date of one trade."""

        # Side and quantity cannot be changed here: that could break
        # the check that you never sell more than you hold.
        # To change those, delete the trade and add it again.

        query = """
            UPDATE trade
            SET price = ?, broker_fee = ?, tax = ?, broker = ?, day = ?
            WHERE id = ?
        """

        values = (price, broker_fee, tax, broker, day.isoformat(), trade_id)

        with self._connection:
            cursor = self._connection.execute(query, values)

        # rowcount is 0 when no row has this id
        if cursor.rowcount == 0:
            raise TradeNotFoundError(
                f"There is no trade {trade_id}."
            )


def main():
    """Test the different functions of the trade log."""

    connection = sqlite3.connect(":memory:")

    try:

        log = TradeLog(connection)

        # Example instrument and trade
        # These are just test values.

        webn = log.add_instrument(
            "webn",
            "Amundi Prime All Country World UCITS ETF Acc"
        )

        trade = log.add_trade(
            webn.id,
            "BUY",
            3,
            120.50,
            1.00,
            0.43,
            "MeDirect",
            date(2026, 11, 2)
        )

        # Show the instrument and its trades

        print(log.get_instrument(webn.id))

        print(log.trades_for(webn.id))

        print(f"Held: {log.quantity_held(webn.id)} {webn.ticker}")

        print(f"Total of trade {trade.id}: € {trade.total():.2f}")

        print()

        # Test what happens when an instrument does not exist

        try:
            log.get_instrument(99)

        except InstrumentNotFoundError as e:
            print(e)

        # Test adding a trade for an instrument that does not exist

        try:
            log.add_trade(
                99, "BUY", 1, 100.0, 1.00, 0.12, "MeDirect"
            )

        except InstrumentNotFoundError as e:
            print(e)

        # Test adding the same ticker twice

        try:
            log.add_instrument("WEBN", "Same ticker, again")

        except DuplicateTickerError as e:
            print(e)

        # Test selling more units than we own

        try:
            log.add_trade(
                webn.id, "SELL", 5, 125.00, 1.00, 0.75, "MeDirect"
            )

        except InsufficientQuantityError as e:
            print(e)

        # Test adding a trade with an invalid quantity

        try:
            log.add_trade(
                webn.id, "BUY", 0, 120.00, 1.00, 0.00, "MeDirect"
            )

        except sqlite3.IntegrityError as e:
            print(f"Refused: {e}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
