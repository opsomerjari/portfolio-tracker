"""Database access for the trade log"""

import sqlite3
from dataclasses import dataclass
from datetime import date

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
    """Exception when there is no instrument with the given id."""


class DuplicateTickerError(Exception):
    """Exception when an instrument with the same ticker already exists."""


class InsufficientQuantityError(Exception):
    """Exception when a sale is larger than the quantity held."""


@dataclass
class Instrument:
    """One ETF or a regular share."""
    id: int
    ticker: str
    name: str


@dataclass
class Trade:
    """One buy or sell order of an instrument."""
    id: int
    instrument_id: int
    day: date
    side: str
    quantity: int
    price: float
    broker_fee: float
    tax: float
    broker: str

    def total(self):
        """Return what the trade cost (buy) or brought in (sell), fees and tax included."""
        amount = self.quantity * self.price
        if self.side == "BUY":
            return amount + self.broker_fee + self.tax
        # on a sale the costs come off what you receive
        return amount - self.broker_fee - self.tax


class TradeLog:
    """Owns a connection to a trade-log database."""

    def __init__(self, connection):
        """Take an open connection, switch on foreign keys and create the tables."""
        self._connection = connection

        # foreign keys are off by default in SQLite, on every new connection
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.executescript(SCHEMA)

    # ---------- instruments ----------

    def add_instrument(self, ticker, name):
        """Insert an instrument and return it, with its new id."""
        # 'webn' and ' WEBN' must be the same ticker, or UNIQUE cannot protect us
        ticker = ticker.strip().upper()

        query = "INSERT INTO instrument (ticker, name) VALUES (?, ?)"
        try:
            with self._connection:
                cursor = self._connection.execute(query, (ticker, name))
        except sqlite3.IntegrityError:
            raise DuplicateTickerError(f"There is already an instrument {ticker}.")

        return Instrument(cursor.lastrowid, ticker, name)

    def get_instrument(self, instrument_id):
        """Return the instrument with this id, or raise InstrumentNotFoundError."""
        query = "SELECT id, ticker, name FROM instrument WHERE id = ?"
        row = self._connection.execute(query, (instrument_id,)).fetchone()

        if row is None:
            raise InstrumentNotFoundError(f"There is no instrument {instrument_id}.")
        return Instrument(*row)

    def all_instruments(self):
        """Return every instrument as a list of Instrument objects, sorted by ticker."""
        query = "SELECT id, ticker, name FROM instrument ORDER BY ticker"
        rows = self._connection.execute(query).fetchall()

        return [Instrument(*row) for row in rows]

    # ---------- trades ----------

    def quantity_held(self, instrument_id):
        """Return how many units of an instrument are held: bought minus sold."""
        query = """
            SELECT side, SUM(quantity)
            FROM trade
            WHERE instrument_id = ?
            GROUP BY side
        """
        rows = self._connection.execute(query, (instrument_id,)).fetchall()

        totals = dict(rows)  # for example {'BUY': 3, 'SELL': 1}
        # get with 0: an instrument that was never sold has no 'SELL' key
        return totals.get("BUY", 0) - totals.get("SELL", 0)

    def add_trade(self, instrument_id, side, quantity, price, broker_fee, tax, broker, day=None):
        """Record a buy or a sell and return it as a Trade."""
        self.get_instrument(instrument_id)  # raises if there is no such instrument

        if side == "SELL":
            held = self.quantity_held(instrument_id)
            if quantity > held:
                raise InsufficientQuantityError(f"Cannot sell {quantity}: only {held} held.")

        day = day or date.today()

        query = """
            INSERT INTO trade (instrument_id, day, side, quantity, price,
                               broker_fee, tax, broker)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        values = (instrument_id, day.isoformat(), side, quantity, price,
                  broker_fee, tax, broker)
        with self._connection:
            cursor = self._connection.execute(query, values)

        return Trade(cursor.lastrowid, instrument_id, day, side, quantity,
                     price, broker_fee, tax, broker)

    def trades_for(self, instrument_id):
        """Return every trade of an instrument as a list of Trade objects, oldest first."""
        query = """
            SELECT id, instrument_id, day, side, quantity, price, broker_fee, tax, broker
            FROM trade
            WHERE instrument_id = ?
            ORDER BY day, id
        """
        rows = self._connection.execute(query, (instrument_id,)).fetchall()

        trades = []
        for row in rows:
            trade = Trade(*row)
            # the day comes back as ISO text: SQLite has no date type
            trade.day = date.fromisoformat(trade.day)
            trades.append(trade)
        return trades


def main():
    """Try the trade log: one row in each table, read back, and every exception raised."""
    connection = sqlite3.connect(":memory:")
    try:
        log = TradeLog(connection)

        # sample values, not real ones. ;-)
        webn = log.add_instrument("webn", "Amundi Prime All Country World UCITS ETF Acc")
        trade = log.add_trade(webn.id, "BUY", 3, 120.50, 1.00, 0.43, "MeDirect",
                              date(2026, 11, 2))
        print(log.get_instrument(webn.id))
        print(log.trades_for(webn.id))
        print(f"Held: {log.quantity_held(webn.id)} {webn.ticker}")
        print(f"Total of trade {trade.id}: € {trade.total():.2f}")
        print()

        try:
            log.get_instrument(99)
        except InstrumentNotFoundError as e:
            print(e)

        try:
            log.add_trade(99, "BUY", 1, 100.0, 1.00, 0.12, "MeDirect")
        except InstrumentNotFoundError as e:
            print(e)

        try:
            log.add_instrument("WEBN", "Same ticker, again")
        except DuplicateTickerError as e:
            print(e)

        try:
            log.add_trade(webn.id, "SELL", 5, 125.00, 1.00, 0.75, "MeDirect")
        except InsufficientQuantityError as e:
            print(e)

        try:
            log.add_trade(webn.id, "BUY", 0, 120.00, 1.00, 0.00, "MeDirect")
        except sqlite3.IntegrityError as e:
            print(f"Refused: {e}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()