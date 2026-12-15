"""Tests for the trade log: the database, a calculation and the error cases."""

import sqlite3
from datetime import date

import pytest

from portfolio_tracker.database import (
    InsufficientQuantityError,
    TradeLog,
    TradeNotFoundError,
)
from portfolio_tracker.reports import export_csv, portfolio_overview


@pytest.fixture
def log():
    """A fresh trade log, in memory, for one test."""
    connection = sqlite3.connect(":memory:")
    yield TradeLog(connection)
    connection.close()


# nr 1
def test_an_instrument_that_is_added_comes_back(log):
    instrument = log.add_instrument("webn", "Amundi Prime All Country World")
    found = log.get_instrument(instrument.id)

    # the ticker is stored in capitals, whatever the user typed
    assert found.ticker == "WEBN"
    assert found.name == "Amundi Prime All Country World"


# nr 2
def test_quantity_held_is_bought_minus_sold(log):
    # arrange
    webn = log.add_instrument("WEBN", "Amundi Prime All Country World")
    log.add_trade(webn.id, "BUY", 3, 120.50, 1.00, 0.43, "MeDirect", date(2026, 11, 2))
    log.add_trade(webn.id, "SELL", 1, 125.00, 1.00, 0.15, "MeDirect", date(2026, 11, 30))

    # act
    held = log.quantity_held(webn.id)

    # assert
    assert held == 2


# nr 3
def test_selling_more_than_held_raises(log):
    webn = log.add_instrument("WEBN", "Amundi Prime All Country World")
    log.add_trade(webn.id, "BUY", 3, 120.50, 1.00, 0.43, "MeDirect", date(2026, 11, 2))

    with pytest.raises(InsufficientQuantityError):
        log.add_trade(webn.id, "SELL", 5, 125.00, 1.00, 0.75, "MeDirect", date(2026, 11, 30))


# nr 4
def test_deleting_a_buy_that_was_partly_sold_is_refused(log):
    webn = log.add_instrument("WEBN", "Amundi Prime All Country World")
    buy = log.add_trade(webn.id, "BUY", 3, 120.50, 1.00, 0.43, "MeDirect", date(2026, 11, 2))
    log.add_trade(webn.id, "SELL", 1, 125.00, 1.00, 0.15, "MeDirect", date(2026, 11, 30))

    with pytest.raises(InsufficientQuantityError):
        log.delete_trade(buy.id)

    # the refused delete must not have removed anything
    assert log.quantity_held(webn.id) == 2


# nr 5
def test_portfolio_overview_includes_costs_in_average_price(log):
    webn = log.add_instrument("WEBN", "Amundi Prime All Country World")
    log.add_trade(webn.id, "BUY", 3, 120.50, 1.00, 0.43, "MeDirect", date(2026, 11, 2))

    overview = portfolio_overview(log)

    # (3 x 120.50 + 1.00 + 0.43) / 3 = 120.98
    assert overview[0]["average price"] == pytest.approx(120.98)
    assert overview[0]["invested"] == pytest.approx(362.93)


# nr 6
def test_an_updated_trade_has_the_new_values(log):
    webn = log.add_instrument("WEBN", "Amundi Prime All Country World")
    trade = log.add_trade(webn.id, "BUY", 3, 120.50, 1.00, 0.43, "MeDirect", date(2026, 11, 2))

    log.update_trade(trade.id, 119.80, 0.50, 0.43, "Bolero", date(2026, 11, 3))
    changed = log.get_trade(trade.id)

    assert changed.price == pytest.approx(119.80)
    assert changed.broker_fee == pytest.approx(0.50)
    assert changed.broker == "Bolero"
    assert changed.day == date(2026, 11, 3)

    # side and quantity are not changed
    assert changed.side == "BUY"
    assert changed.quantity == 3


# nr 7
def test_updating_a_trade_that_does_not_exist_raises(log):
    with pytest.raises(TradeNotFoundError):
        log.update_trade(99, 120.00, 1.00, 0.43, "MeDirect", date(2026, 11, 2))


# nr 8
def test_export_csv_writes_a_header_and_one_row(log, tmp_path):
    webn = log.add_instrument("WEBN", "Amundi Prime All Country World")
    log.add_trade(webn.id, "BUY", 3, 120.50, 1.00, 0.43, "MeDirect",
                  date(2026, 11, 2))
    path = tmp_path / "portfolio.csv"

    export_csv(portfolio_overview(log), path)

    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    assert lines[0] == "ticker,name,units held,average price,invested"
    assert lines[1].startswith("WEBN,")
