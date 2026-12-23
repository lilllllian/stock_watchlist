import sqlite3
from stock_watchlist import get_price_history, InvalidSymbolError
from datetime import date

DATABASE = "stocks.db"

def create_tables():
    # 1. Connect to the database (or create it if it doesn't exist)
    connection = sqlite3.connect(DATABASE)
    # 2. Create a cursor object to execute SQL commands
    cursor = connection.cursor()

    # 3. Send a SQL command, written as a normal Python string
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            date TEXT NOT NULL,
            close_price REAL NOT NULL,
            UNIQUE (symbol, date)
        )
    """)
    
    # Create a table to store the last fatched date for each stock symbol
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS last_fetched(
            symbol TEXT PRIMARY KEY,
            fetched_on TEXT NOT NULL
        )
    """)
    
    # 4. Commit the changes and close the connection
    connection.commit()
    connection.close()
    
def save_prices(symbol, history):
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()
    
    for date, closing_price in history:
        cursor.execute("""
            INSERT OR REPLACE INTO stock_prices (symbol, date, close_price)
            VALUES (?, ?, ?)
        """, (symbol, date, closing_price))
        
    connection.commit()
    connection.close()
    
def get_saved_prices(symbol):
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()
    
    # ORDER BY date ASC: oldest first, so the chart reads left to right
    cursor.execute("""
        SELECT date, close_price FROM stock_prices
        WHERE symbol = ? 
        ORDER BY date ASC
    """, (symbol,)) # (symbol,) is a tuple with one element, which execute() requires for this SQL query 
    
    # fetch all the rows returned by the query
    rows = cursor.fetchall()
    connection.close()
    
    return rows

def record_fetch(symbol):
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()
    
    cursor.execute("""
        INSERT OR REPLACE INTO last_fetched (symbol, fetched_on)
        VALUES (?, ?)
    """, (symbol, str(date.today())))
    
    connection.commit()
    connection.close()
    
def get_last_fetched(symbol):
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()
    
    cursor.execute("""
        SELECT fetched_on FROM last_fetched
        WHERE symbol = ?
    """, (symbol,))
    
    row = cursor.fetchone()
    connection.close()
    
    if row is None:
        return None
    return row[0]

if __name__ == "__main__":
    create_tables()
    symbol = input("Enter the stock symbol: ").strip().upper()
    try:
        history = get_price_history(symbol)
        save_prices(symbol, history)
        print(f"Saved {len(history)} price records for {symbol}.")
        saved_prices = get_saved_prices(symbol)
        print(f"Retrieved {len(saved_prices)} saved price records for {symbol}.")
        record_fetch(symbol)
        print(f"Last fetched date for {symbol}: {get_last_fetched(symbol)}")
        
        # If the symbol has never been saved, get_last_fetched will return None
        print(f"NOTSAVED (never saved) last fetched on: {get_last_fetched('NOTSAVED')}")
    except InvalidSymbolError:
        print(f"No stock data found for {symbol}")