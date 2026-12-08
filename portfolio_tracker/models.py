"""The data classes used in the trade log."""

from dataclasses import dataclass
from datetime import date


@dataclass
class Instrument:
    """Information about one ETF or share."""

    id: int
    ticker: str
    name: str


@dataclass
class Trade:
    """Information about one buy or sell order."""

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
        """Calculate the total cost (buy) or income (sell) of a trade."""

        amount = self.quantity * self.price

        # When buying, you pay the costs on top of the price
        if self.side == "BUY":
            return amount + self.broker_fee + self.tax

        # When selling, the costs come off what you receive
        return amount - self.broker_fee - self.tax
