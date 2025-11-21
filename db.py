# db.py
# Simple MongoDB connection module used by other modules.

import os                               # standard library: interacting with OS env vars
from pymongo import MongoClient         # pymongo: MongoDB client
from dotenv import load_dotenv          # python-dotenv: load .env file into environment

# Load environment variables from a .env file in project root
load_dotenv()

# Read MongoDB connection string from env var, use local default if missing
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")

# Create a MongoClient instance connected to the provided URI
client = MongoClient(MONGODB_URI)

# Select (or create) a database named 'hotel_room_service'
db = client["hotel_room_service"]

# Collections used by application:
menu_col = db["menu"]        # menu items collection
guests_col = db["guests"]    # guest profiles and conversation history
orders_col = db["orders"]    # placed orders
