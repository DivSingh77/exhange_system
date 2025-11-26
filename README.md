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
├── frontend/                 # React + Vite frontend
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

## Web UI (React)

Install backend + frontend dependencies:

```bash
pip install -r requirements.txt
cd frontend
npm install
```

### Local development

Run Flask for the API:

```bash
python server.py
```

In another terminal run the React dev server (comes with an `/api` proxy to Flask):

```bash
cd frontend
npm run dev
```

Open the printed Vite URL (usually `http://127.0.0.1:5173`) to interact with the live dashboard.

### Production build

```bash
cd frontend
npm run build
```

This produces static assets in `frontend/dist`. `server.py` automatically serves that build at
`http://127.0.0.1:5000`, so you only need to run `python server.py` to get both the API and the UI.

