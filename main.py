"""Start the portfolio tracker: read the settings, open the database, start the menu."""

import json
import sqlite3
import sys

from portfolio_tracker.cli import run_menu
from portfolio_tracker.database import TradeLog

SETTINGS_FILE = "settings.json"


def load_settings(filename):
    """Return the settings from a JSON file as a dictionary."""
    with open(filename, encoding="utf-8") as f:
        return json.load(f)


def main():
    """Read the settings, open the database and start the menu."""
    try:
        settings = load_settings(SETTINGS_FILE)
        database = settings["database"]

    except FileNotFoundError:
        print(f"There is no {SETTINGS_FILE}. Copy settings.example.json to {SETTINGS_FILE}.")
        sys.exit(1)

    except json.JSONDecodeError as e:
        print(f"{SETTINGS_FILE} is not valid JSON: {e}")
        sys.exit(1)

    except KeyError:
        print(f'{SETTINGS_FILE} has no "database" entry.')
        sys.exit(1)

    # no os.path.exists check here, on purpose: on the first run the database
    # does not exist yet, and TradeLog creates the tables from SCHEMA
    try:
        connection = sqlite3.connect(database)

    except sqlite3.Error as e:
        print(f"Cannot open database {database}: {e}")
        sys.exit(1)

    try:
        log = TradeLog(connection)
        run_menu(log)

    except sqlite3.Error as e:
        print(f"Cannot use database {database}: {e}")
        sys.exit(1)

    # Ctrl+C (or Ctrl+Z on Windows) stops the program without a traceback
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
