import pytest
import price_api
from price_api import InvalidSymbolError, get_price_history, get_live_price

class FakeResponse:
    """Pretends to be what requests.get returns."""
    def __init__(self, json_data):
        self._json_data = json_data

    def json(self):
        return self._json_data

def test_get_price_history(monkeypatch):
    # define the fake data to be returned by the mocked requests.get
    fake_data = {
        "meta": "ok",
        "values": [
            {"datetime": "2026-12-22", "close": "254.31"},
            {"datetime": "2026-12-19", "close": "252.80"},
        ],
    }

    # replace requests.get (as stock_watchlist uses it) with a lambda that returns a FakeResponse
    monkeypatch.setattr(price_api.requests, "get", lambda url, params: FakeResponse(fake_data))
    
    assert get_price_history("AAPL") == [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    
def test_get_price_history_empty_result(monkeypatch):
    # define the fake data to be returned by the mocked requests.get
    fake_data = {
        "meta": "ok",
        "values": [],
    }

    # replace requests.get (as stock_watchlist uses it) with a lambda that returns a FakeResponse
    monkeypatch.setattr(price_api.requests, "get", lambda url, params: FakeResponse(fake_data))
    
    assert get_price_history("AAPL") == []
    
def test_get_price_history_invalid_symbol(monkeypatch):
    fake_error_data = {"code":404, "message":"symbol not found", "status":"error"}
    monkeypatch.setattr(price_api.requests, "get", lambda url, params: FakeResponse(fake_error_data))
    
    with pytest.raises(InvalidSymbolError):
        get_price_history("ABC")
        
def test_get_live_price(monkeypatch):
    fake_data = {
        "price": "254.31"
    }
    
    monkeypatch.setattr(price_api.requests, "get", lambda url, params: FakeResponse(fake_data))
    
    assert get_live_price("AAPL") == 254.31
            
def test_get_live_price_invalid_symbol(monkeypatch):
    fake_error_data = {"code":404, "message":"symbol not found", "status":"error"}
    monkeypatch.setattr(price_api.requests, "get", lambda url, params: FakeResponse(fake_error_data))
    
    with pytest.raises(InvalidSymbolError):
        get_live_price("ABC")