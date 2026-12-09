"""Reports of the trade log: the portfolio overview and its CSV export."""

import csv

# The columns of the report, in this order
FIELDNAMES = ["ticker", "name", "units held", "average price", "invested"]


def portfolio_overview(log):
    """Return one dictionary per instrument that is still held, sorted by ticker."""

    overview = []

    for instrument in log.all_instruments():

        held = log.quantity_held(instrument.id)

        # Everything sold, not in the portfolio anymore
        if held == 0:
            continue

        buys = [trade for trade in log.trades_for(instrument.id)
                if trade.side == "BUY"]

        # The average price paid per unit, extra broker fees and tax included
        bought = sum([trade.quantity for trade in buys])
        paid = sum([trade.total() for trade in buys])
        average_price = paid / bought

        overview.append({
            "ticker": instrument.ticker,
            "name": instrument.name,
            "units held": held,
            "average price": round(average_price, 2),
            "invested": round(held * average_price, 2),
        })

    return overview


def export_csv(rows, filename):
    """Write the rows of the portfolio overview to a CSV file."""

    # newline="" or Excel shows a blank line between every row
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
