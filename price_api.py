import requests
import os 
from dotenv import load_dotenv

# load the environment variables from the .env file
load_dotenv()
# get the api key from the .env file
api_key = os.getenv("TWELVE_DATA_API_KEY")

history_url = "https://api.twelvedata.com/time_series"
price_url = "https://api.twelvedata.com/price"

class InvalidSymbolError(ValueError):
    pass

def get_price_history(symbol):
    # define the parameters for the API request
    params = {
        "symbol": symbol, 
        "interval": "1day",
        "outputsize": 126, # number of data points to return
        "apikey": api_key,
    }

    # requests.get(the address of the api, params=the parameters we want to send)
    response = requests.get(history_url, params=params)
    data = response.json()

    # check if the response contains an error message
    
    if data.get("status") == "error":
        raise InvalidSymbolError(f"Invalid stock symbol: {symbol}")
    
    # check if the response contains the "values" key
    values = data.get("values", [])
    
    # turn each value into a (date, closing_price) tuple
    history = [
        (item["datetime"], float(item["close"])) for item in values
    ]
    return history

def get_live_price(symbol):
    params = {
        "symbol": symbol,
        "apikey": api_key,
    }
    
    response = requests.get(price_url, params=params)
    data = response.json() # data is {"price": "254.13"}
    
    if data.get("status") == "error":
        raise InvalidSymbolError(f"Invalid stock symbol: {symbol}")
    
    return float(data["price"])
    
if __name__ == "__main__":
    stock_symbol = input("Enter the stock symbol: ").strip().upper()
    
    # get the price history for the stock symbol
    try:
        prices = get_price_history(stock_symbol)
        if not prices:
            print(f"No price history found for {stock_symbol}")
        else:
            print(prices)
    except InvalidSymbolError:
        print(f"Invalid stock symbol: {stock_symbol}")