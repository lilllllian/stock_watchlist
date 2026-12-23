import sqlite3
import pytest
import database 
from datetime import date
from stock_watchlist import InvalidSymbolError


@pytest.fixture(autouse=True)
def temp_db(monkeypatch, tmp_path):
    # Use a temporary database for testing
    monkeypatch.setattr(database, "DATABASE", str(tmp_path / "test.db"))
    database.create_tables()
    
# 1. Test that saving the same history twice still gives only 2 rows (checks UNIQUE constraint)
def test_stock_prices_not_duplicate():
    history = [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    database.save_prices("AAPL", history)
    database.save_prices("AAPL", history)  # Save the same prices again
    assert len(database.get_saved_prices("AAPL")) == 2

# 2. Test that a symbol never fetched should return None for `last_fetched`
def test_get_last_fetched_symbols_never_fetched():
    # Test that symbols that have never been fetched return a None
    result = database.get_last_fetched("ABC")
    assert result is None

# 3. Test that `record_fetch` updates the last fetched date for a symbol
def test_record_fetch_and_get_last_fetched():
    database.record_fetch("AMZN")
    result = database.get_last_fetched("AMZN")
    assert result == str(date.today())
    
# 4. Test that `get_prices` on a new symbol calls the fake API once and returns the prices oldest first
def test_get_prices_new_symbol(monkeypatch):   
    calls = []
    def fake_get_price_history(symbol):
        calls.append(symbol)
        return [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    
    prices = database.get_prices("AAPL")
    assert len(calls) == 1  # Should call the fake API once
    assert prices == [("2026-12-19", 252.80), ("2026-12-22", 254.31)] # Should be sorted oldest first
 
# 5. Test that calling `get_prices` twice still calls the fake API only once   
def test_get_prices_fetches_only_once(monkeypatch):   
    calls = []
    def fake_get_price_history(symbol):
        calls.append(symbol)
        return [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    
    database.get_prices("AAPL")
    database.get_prices("AAPL")  # Should not call get_price_history again
    assert len(calls) == 1  # Only one call should have been made
  
# 6. Test that if `last_fetched` holds an earlier date, `get_prices` fetches again
def test_get_prices_refetches_after_earlier_day(monkeypatch):
    calls = []
    connection = sqlite3.connect(database.DATABASE)
    cursor = connection.cursor()
    
    cursor.execute("""
        INSERT OR REPLACE INTO last_fetched (symbol, fetched_on)
        VALUES (?, ?)          
    """, ("AAPL", "2026-03-23"))
    
    connection.commit()
    connection.close()
    
    def fake_get_price_history(symbol):
        calls.append(symbol)
        return [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    database.get_prices("AAPL")
    
    assert len(calls) == 1
    assert database.get_last_fetched("AAPL") == str(date.today())

# 7. Test that an invalid symbol raises InvalidSymbolError, and nothing is saved
def test_get_prices_invalid_symbol(monkeypatch):
    def fake_get_price_history(symbol):
        raise InvalidSymbolError(f"Invalid stock symbol: {symbol}")  # fake: just fails
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    
    # test body start here
    with pytest.raises(InvalidSymbolError):
        database.get_prices("ABC")
    assert database.get_saved_prices("ABC") == []