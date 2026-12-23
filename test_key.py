import os
from dotenv import load_dotenv

load_dotenv()                                  # reads the .env file in this folder
key = os.getenv("TWELVE_DATA_API_KEY")         # gets the value

print("Key found!" if key else "No key found")