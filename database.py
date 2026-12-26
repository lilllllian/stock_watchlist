import sqlite3
from price_api import get_price_history, InvalidSymbolError
from datetime import date

DATABASE = "stocks.db"

def create_tables():
    # Connect to the database (or create it if it doesn't exist)
    connection = sqlite3.connect(DATABASE)
    
    try:
        # Create a cursor object to execute SQL commands
        cursor = connection.cursor()

        # Send a SQL command, written as a normal Python string
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stock_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                date TEXT NOT NULL,
                close_price REAL NOT NULL,
                UNIQUE (symbol, date)
            )
        """)
        
        # Create a table to store the last fetched date for each stock symbol
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS last_fetched(
                symbol TEXT PRIMARY KEY,
                fetched_on TEXT NOT NULL
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS watchlist(
                symbol TEXT PRIMARY KEY,
                added_on TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alert (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                target_price REAL NOT NULL CHECK (target_price > 0),
                direction TEXT NOT NULL CHECK (direction IN ('buy', 'sell')),
                created_on TEXT NOT NULL
            )
        """)    
        
        # Commit the changes and close the connection
        connection.commit()
        
    finally:
        connection.close()
    
def save_prices(symbol, history):
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        for day, closing_price in history:
            cursor.execute("""
                INSERT OR REPLACE INTO stock_prices (symbol, date, close_price)
                VALUES (?, ?, ?)
            """, (symbol, day, closing_price))
        connection.commit()
    finally:
        connection.close()
    
def get_saved_prices(symbol):
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        
        # ORDER BY date ASC: oldest first, so the chart reads left to right
        cursor.execute("""
            SELECT date, close_price FROM stock_prices
            WHERE symbol = ? 
            ORDER BY date ASC
        """, (symbol,)) # (symbol,) is a tuple with one element, which execute() requires for this SQL query 

        # fetch all the rows returned by the query
        rows = cursor.fetchall()
    finally:
        connection.close()
    
    return rows

def record_fetch(symbol):
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO last_fetched (symbol, fetched_on)
            VALUES (?, ?)
        """, (symbol, str(date.today())))
        connection.commit()
    finally:
        connection.close()
    
def get_last_fetched(symbol):
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT fetched_on FROM last_fetched
            WHERE symbol = ?
        """, (symbol,))
        row = cursor.fetchone()
    finally:
        connection.close()
    
    if row is None:
        return None
    return row[0]

def get_prices(symbol):
    if get_last_fetched(symbol) == str(date.today()):
        return get_saved_prices(symbol)
    else:
        print("Fetching from API...")
        history = get_price_history(symbol)
        save_prices(symbol, history)
        record_fetch(symbol)
        return get_saved_prices(symbol)
    
def add_to_watchlist(symbol):
    get_prices(symbol)
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO watchlist(symbol, added_on)
            VALUES(?, ?)
        """, (symbol, str(date.today())))
        connection.commit()
    finally:
        connection.close()
    
def get_watchlist():
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT symbol FROM watchlist 
            ORDER BY symbol
        """)
        rows = cursor.fetchall()
    finally:
        connection.close()
    
    return [item[0] for item in rows]
    
def remove_from_watchlist(symbol):
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            DELETE FROM watchlist 
            WHERE symbol = ?
        """, (symbol,))          
        connection.commit()
    finally:
        connection.close()
    
def add_alert(symbol, target_price, direction):
    get_prices(symbol)
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO alert(symbol, target_price, direction, created_on) 
            VALUES (?, ?, ?, ?)          
        """, (symbol, target_price, direction, str(date.today())))
        connection.commit()
    finally:
        connection.close()
    
def get_alerts():
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, symbol, target_price, direction, created_on FROM alert
            ORDER BY symbol, id
        """)
        rows = cursor.fetchall()
    finally:
        connection.close()
    
    return rows

def remove_alert(alert_id):
    connection = sqlite3.connect(DATABASE)
    try:
        cursor = connection.cursor()
        cursor.execute("""
            DELETE FROM alert
            WHERE id = ?
        """, (alert_id,))
        connection.commit()
    finally:
        connection.close()
    
def is_triggered(direction, target_price, price):
    if direction == "buy":
        return price <= target_price
    else:
        return price >= target_price

if __name__ == "__main__":
    create_tables()        
    print(get_watchlist())           
    print(get_alerts())            