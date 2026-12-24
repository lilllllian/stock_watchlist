# Flask: the web framework. jsonify: turns Python lists/dicts into a JSON response
from flask import Flask, jsonify, render_template
from database import create_tables, get_prices, get_watchlist, add_to_watchlist, remove_from_watchlist
from stock_watchlist import InvalidSymbolError

# Create the web app. __name__ tells Flask where this file is, so it can find folders like templates/ later
app = Flask(__name__)
create_tables() # make sure the tables exist when the server starts

# When someone visits /prices/<something>, Flask runs prices() below and passes the <something> part in as `symbol`
@app.route("/prices/<symbol>")
def prices(symbol):
    # Strings can't change in place, so store the uppercase copy
    # This way "aapl" and "AAPL" use the same saved rows
    symbol = symbol.upper()
    try:
        # get_prices returns tuples, oldest first: [("2026-12-19", 252.8), ...]
        # Turn each tuple into a dict with names, for the chart page
        result = [{"date": day, "close": close} for day, close in get_prices(symbol)]
        # Send the list as JSON with status 200 (success)
        return jsonify(result)
    except InvalidSymbolError:
        # The API didn't know this symbol: send an error message with status 404 (not found)
        return jsonify({"error": "No matching results"}), 404
        
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/watchlist")
def watchlist():
    return jsonify(get_watchlist())

@app.route("/watchlist/<symbol>", methods=["POST"])
def add_symbol(symbol):
    try:
        add_to_watchlist(symbol.upper())
        return jsonify(get_watchlist())
    except InvalidSymbolError:
        return jsonify({"error": "No matching results"}), 404
    
@app.route("/watchlist/<symbol>", methods=["DELETE"])
def remove_symbol(symbol):
    remove_from_watchlist(symbol.upper())
    return jsonify(get_watchlist())
    
    
    
    