"""Application configuration and CoinGecko Demo API credentials."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

API_BASE_URL = "https://api.coingecko.com/api/v3"
API_KEY = os.getenv("COINGECKO_API_KEY", "").strip()
DEFAULT_COIN_IDS = [
    "bitcoin", "ethereum", "binancecoin", "solana", "ripple", "dogecoin",
    "cardano", "polkadot",
]
REQUEST_TIMEOUT = 15
CACHE_SECONDS = 20
AUTO_REFRESH_MS = 60_000
