import sqlite3
import pytest
import database 
from datetime import date
from price_api import InvalidSymbolError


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
    
# 8. Test that an empty watchlist gives []
def test_empty_watchlist():
    result = database.get_watchlist()
    assert result == []
    
# 9. Test that after adding one symbol, `get_watchlist()` equals a list with just that symbol
def test_add_one_symbol_to_watchlist(monkeypatch):
    def fake_get_price_history(symbol):
        return [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    database.add_to_watchlist("AAPL")
    assert database.get_watchlist() == ["AAPL"]
    
# 10. Test that no duplicates after adding the same symbol twice, and it appears only once
def test_no_duplicates_in_watchlist(monkeypatch):
    def fake_get_price_history(symbol):
        return [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    database.add_to_watchlist("AAPL")
    database.add_to_watchlist("AAPL")
    assert database.get_watchlist() == ["AAPL"]

# 11. Test that symbols in the watchlist are in alphabetical order
def test_alphabetical_order_in_watchlist(monkeypatch):
    def fake_get_price_history(symbol):
        return [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    database.add_to_watchlist("MSFT")
    database.add_to_watchlist("AAPL")
    assert database.get_watchlist() == ["AAPL", "MSFT"]
    
# 12. Test that remove one symbol from watchlist after adding two
def test_remove_from_watchlist(monkeypatch):
    def fake_get_price_history(symbol):
        return [("2026-12-22", 254.31), ("2026-12-19", 252.80)]
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    database.add_to_watchlist("SPCX")
    database.add_to_watchlist("AAPL")
    database.remove_from_watchlist("AAPL")
    assert database.get_watchlist() == ["SPCX"]
    
# 13. Test that adding an invalid symbol should raise an error and not be in the watchlist
def test_invalid_symbol(monkeypatch):
    def fake_get_price_history(symbol):
        raise InvalidSymbolError(f"Invalid stock symbol: {symbol}")  # fake: just fails
    monkeypatch.setattr(database, "get_price_history", fake_get_price_history)
    # test body start here
    with pytest.raises(InvalidSymbolError):
        database.add_to_watchlist("ABC")
    assert database.get_watchlist() == []
   
# 14. A buy alert triggers when the price is below the target
def test_buy_triggered_below_target():
    assert database.is_triggered("buy", 200, 190)
    
# 15. A buy alert triggers when the price is at the target
def test_buy_triggered_at_target():
    assert database.is_triggered("buy", 200, 200)

# 16. A buy alert doesn't trigger when the price is above the target
def test_buy_not_triggered_above_target():
    assert not database.is_triggered("buy", 200, 220)
    
# 17. A sell alert triggers when the price is above the target
def test_sell_triggered_above_target():
    assert database.is_triggered("sell", 200, 230)
    
# 18. A sell alert triggers when the price is at the target
def test_sell_triggered_at_target():
    assert database.is_triggered("sell", 200, 200)

# 19. A sell alert doesn't trigger when the price is below the target
def test_sell_not_triggered_below_target():
    assert not database.is_triggered("sell", 200, 180)
        
    
    
