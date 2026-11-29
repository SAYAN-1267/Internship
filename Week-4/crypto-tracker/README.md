# Live Cryptocurrency Price Tracker

A Python desktop dashboard that retrieves live cryptocurrency market data from the CoinGecko Demo API. It uses Tkinter, Requests, JSON responses, `python-dotenv`, background threads, and pytest. No prices are bundled or simulated.

## Objectives and features

- Track Bitcoin, Ethereum, BNB, Solana, XRP, Dogecoin, Cardano, and Polkadot by default.
- Search by coin name or symbol, then choose the exact CoinGecko asset when results are ambiguous.
- View live price, 24-hour change, market capitalization, and 24-hour volume in USD or INR.
- See the highest and lowest 24-hour performers, tracked total, loading status, and refresh timestamp.
- Refresh manually or automatically every 60 seconds without blocking the window.
- Handle missing credentials, connectivity, timeout, authentication, rate limit, server, and response errors.

## Technologies

Python 3.10+, Tkinter (included with most Windows Python installers), Requests, CoinGecko Demo API, JSON, python-dotenv, threading, and pytest.

## Project structure

```text
crypto_tracker/
├── main.py
├── crypto_service.py
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── tests/
    └── test_crypto.py
```

`main.py` builds the Tkinter dashboard, dispatches network work to a worker thread, and updates widgets on Tkinter's event loop. `crypto_service.py` provides the API client, short response cache, parsing, and safe error handling. `config.py` loads local settings and the API key. `tests/test_crypto.py` uses fake HTTP responses; it never makes live API requests.

## CoinGecko API and credentials

The app uses the CoinGecko API v3 endpoints `/coins/markets`, `/search`, and `/simple/price`. Requests include the Demo API credential in the `x-cg-demo-api-key` header. Market data is requested for the selected display currency; the simple-price client supports simultaneous USD and INR values.

Create a free Demo API key in your CoinGecko account using the [official API documentation](https://docs.coingecko.com/). Copy `.env.example` to `.env` in this project folder, then replace its placeholder:

```text
COINGECKO_API_KEY=your_actual_demo_key
```

Keep `.env` private. It is ignored by Git. Never paste the key into Python files or README. The committed example contains only a placeholder.

## Windows installation and launch

Install Python 3.10 or newer and ensure the Python launcher is available. Open PowerShell or Command Prompt in the `crypto_tracker` folder:

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` with your key, then launch:

```bat
python main.py
```

## API integration and errors

The market endpoint receives the selected currency and tracked CoinGecko IDs. Search results include IDs, names, symbols, and rank; the user chooses the intended coin before it is added. The service caches identical responses briefly to reduce duplicate calls. A worker thread performs HTTP calls while `after()` handles results and schedules the next refresh. API errors are translated to readable messages without including the credential.

## Tests

With the virtual environment active, run:

```bat
pytest -q
```

Tests cover successful market/search responses, empty results, USD and INR extraction, missing market fields, invalid key, rate limiting, connection failure, timeout, malformed JSON, and server errors. All HTTP behavior is mocked.

## Future improvements

- Add watchlist persistence and configurable tracked assets.
- Add historical price charts and configurable refresh intervals.
- Add an optional export to CSV.
