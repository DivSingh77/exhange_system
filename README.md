# Simplified Exchange System

This repository implements a fully in-house matching engine that supports
multiple users and tradeable instruments. The system purposefully avoids any
third-party exchange APIs: every step—order intake, matching, execution, and
accounting—happens locally.

## Features

- Register users with individual cash balances and multi-instrument positions.
- Define tradeable instruments with tick / lot validation.
- Submit limit buy or sell orders that reserve user funds or inventory.
- Continuous price-time priority matching with trade generation.
- Order lifecycle management (new, partial fill, filled, cancelled).
- Account settlement that releases unused reserves and updates positions.
- Snapshot APIs for order books, open orders, account state, and trade history.

## Project Layout

```
.
├── app.py                    # Example workflow / quick demo
├── server.py                 # Flask server that powers the web UI
├── frontend/                 # Static UI assets
├── exchange_system/
│   ├── __init__.py
│   ├── entities.py           # Core dataclasses & enums
│   ├── order_book.py         # Price-time priority matching logic
│   └── exchange.py           # High-level exchange facade
├── tests/
│   └── test_exchange.py      # Unit tests covering matching & accounting
└── README.md
```

## Running the Console Demo

```bash
python app.py
```

The script seeds a couple of users and instruments, places a few orders, and
prints the resulting trades and account balances.

## Running Tests

```bash
python -m unittest discover -s tests
```

## Web UI

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Start the server (serves both the API and static UI):

   ```bash
   python server.py
   ```

3. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

The UI lets you register users, add instruments, deposit cash or inventory,
place/cancel orders, and watch accounts, trades, and order books update live.

