# Flask: the web framework. jsonify: turns Python lists/dicts into a JSON response
from flask import Flask, jsonify, render_template, request
from database import create_tables, get_prices, get_watchlist, add_to_watchlist, remove_from_watchlist, get_alerts, is_triggered, add_alert, remove_alert
from price_api import InvalidSymbolError, get_live_price
import sqlite3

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
    
@app.route("/alerts")
def alert():
    live_prices = {}
    result = []
    for alert_id, symbol, target_price, direction, created_on in get_alerts():
        if symbol not in live_prices:
            try:
                live_prices[symbol] = get_live_price(symbol)
            except InvalidSymbolError:
                live_prices[symbol] = None
        price = live_prices[symbol]
        if price is None:
            triggered = False
        else:
            triggered = is_triggered(direction, target_price, price)
        result.append({
            "id": alert_id, 
            "symbol": symbol, 
            "target_price": target_price, 
            "direction": direction, 
            "created_on": created_on,
            "price": price,
            "triggered": triggered
        })
        
    return jsonify(result)

@app.route("/alerts", methods=["POST"])
def create_alert():
    data = request.get_json()
    try:
        symbol = data["symbol"].upper()
        target_price = float(data["target_price"])
        direction = data["direction"].lower()
        add_alert(symbol, target_price, direction)
        return jsonify({"ok": True})
    except InvalidSymbolError:
        return jsonify({"error": "No matching results"}), 404
    except ValueError:
        return jsonify({"error": "Target price must be a number"}), 400  # status 400 means "bad request"
    except sqlite3.IntegrityError:
        return jsonify({"error": "Invalid target or direction"}), 400
    
@app.route("/alerts/<int:alert_id>", methods=["DELETE"])
def delete_alert(alert_id):
    remove_alert(alert_id)
    return jsonify({"ok": True})
    