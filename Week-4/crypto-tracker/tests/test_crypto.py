import requests
import pytest

from crypto_service import CryptoAPIError, CryptoService


class FakeResponse:
    def __init__(self, data=None, status=200, json_error=False):
        self.data, self.status_code, self.ok, self.json_error = data, status, status < 400, json_error

    def json(self):
        if self.json_error:
            raise ValueError("bad json")
        return self.data


class FakeSession:
    def __init__(self, response=None, exception=None):
        self.response, self.exception, self.calls = response, exception, []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if self.exception:
            raise self.exception
        return self.response


def test_market_data_success():
    session = FakeSession(FakeResponse([{"id": "bitcoin", "current_price": 70000}]))
    assert CryptoService("key", session).get_markets(["bitcoin"], "usd")[0]["current_price"] == 70000
    assert session.calls[0][1]["params"]["vs_currency"] == "usd"


def test_search_success_and_query():
    session = FakeSession(FakeResponse({"coins": [{"id": "bitcoin", "symbol": "btc"}]}))
    assert CryptoService("key", session).search_coins("btc")[0]["id"] == "bitcoin"
    assert session.calls[0][1]["params"]["query"] == "btc"


def test_invalid_search_empty():
    session = FakeSession(FakeResponse({"coins": []}))
    assert CryptoService("key", session).search_coins("unknown") == []


@pytest.mark.parametrize("status, text", [(401, "API key"), (429, "rate limit"), (503, "temporarily")])
def test_http_errors(status, text):
    with pytest.raises(CryptoAPIError, match=text):
        CryptoService("key", FakeSession(FakeResponse({}, status))).get_markets(["bitcoin"])


@pytest.mark.parametrize("exception, text", [
    (requests.ConnectionError(), "internet"), (requests.Timeout(), "timed out")])
def test_connection_and_timeout(exception, text):
    with pytest.raises(CryptoAPIError, match=text):
        CryptoService("key", FakeSession(exception=exception)).get_markets(["bitcoin"])


def test_missing_api_key():
    with pytest.raises(CryptoAPIError, match="missing"):
        CryptoService("").get_markets(["bitcoin"])


def test_unexpected_json_and_market_shape():
    with pytest.raises(CryptoAPIError, match="unreadable"):
        CryptoService("key", FakeSession(FakeResponse(json_error=True))).get_markets(["bitcoin"])
    with pytest.raises(CryptoAPIError, match="unexpected market"):
        CryptoService("key", FakeSession(FakeResponse({"oops": 1}))).get_markets(["bitcoin"])


def test_usd_inr_price_extraction():
    response = {"bitcoin": {"usd": 70000, "inr": 5800000}}
    session = FakeSession(FakeResponse(response))
    prices = CryptoService("key", session).get_prices(["bitcoin"])
    assert prices["bitcoin"]["usd"] == 70000
    assert prices["bitcoin"]["inr"] == 5800000
    assert session.calls[0][1]["params"]["vs_currencies"] == "usd,inr"


def test_missing_market_fields_are_preserved():
    data = [{"id": "bitcoin", "current_price": None, "market_cap": None}]
    assert CryptoService("key", FakeSession(FakeResponse(data))).get_markets(["bitcoin"])[0]["market_cap"] is None
