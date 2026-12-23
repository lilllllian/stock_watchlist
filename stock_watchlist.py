import requests
import os 
from dotenv import load_dotenv

# load the environment variables from the .env file
load_dotenv()
# get the api key from the .env file
key = os.getenv("TWELVE_DATA_API_KEY")

url = "https://api.twelvedata.com/time_series"

class InvalidSymbolError(ValueError):
    pass

def get_price_history(s_symbol):
    # define the parameters for the API request
    params = {
        "symbol": s_symbol, 
        "interval": "1day",
        "outputsize": 126, # number of data points to return
        "apikey": key,
    }

    # request.get(the address of the api, params=the parameters we want to send)
    response = requests.get(url, params=params)
    data = response.json()

    # check if the response contains an error message
    
    if data.get("status") == "error":
        raise InvalidSymbolError(f"Invalid stock symbol: {s_symbol}")
    
    # check if the response contains the "values" key
    values = data.get("values", [])
    
    # if there are no values, return an empty list
    history = [
        (item["datetime"], float(item["close"])) for item in values
    ]
    return history
    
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