# db_seed.py
# Script to seed the MongoDB with sample menu items and a sample guest profile.
# Run once before using the server: python db_seed.py

from db import menu_col, guests_col       # import collection references
from utils import now_iso                 # timestamp helper

# Remove any existing documents in these collections to create a clean seed.
menu_col.delete_many({})                 # clear menu collection
guests_col.delete_many({})               # clear guests collection

# Define a small menu with diet tags and ingredients to allow conflict checks.
menu_items = [
    {
        "_id": "club_sandwich",            # unique item id string
        "name": "Club Sandwich",           # display name
        "price": 8.5,                      # price in dollars
        "available": True,                 # whether kitchen has it currently
        "ingredients": ["bread", "chicken", "lettuce", "tomato", "mayo"],  # ingredient list
        "diet_tags": ["non-vegetarian"]    # diet/category tags
    },
    {
        "_id": "vegan_bowl",
        "name": "Vegan Bowl",
        "price": 9.0,
        "available": True,
        "ingredients": ["quinoa", "tofu", "greens", "avocado"],
        "diet_tags": ["vegan", "gluten-free"]
    },
    {
        "_id": "cheese_pizza",
        "name": "Cheese Pizza",
        "price": 7.0,
        "available": True,
        "ingredients": ["wheat", "cheese", "tomato"],
        "diet_tags": ["vegetarian"]
    },
    {
        "_id": "peanut_cookie",
        "name": "Peanut Cookie",
        "price": 2.0,
        "available": True,
        "ingredients": ["peanut", "flour", "sugar"],
        "diet_tags": ["vegetarian", "contains-nuts"]
    },
    {
        "_id": "pancakes",
        "name": "Buttermilk Pancakes",
        "price": 6.0,
        "available": True,
        "ingredients": ["milk", "egg", "flour"],
        "diet_tags": ["contains-dairy", "contains-egg"]
    },
    {
        "_id": "black_coffee",
        "name": "Black Coffee",
        "price": 2.5,
        "available": True,
        "ingredients": ["coffee"],
        "diet_tags": ["vegan", "gluten-free"]
    }
]

# Insert menu items into MongoDB
menu_col.insert_many(menu_items)

# Create a sample guest profile with basic preferences and empty conversation history
guest_doc = {
    "_id": "guest_1001",                   # unique guest id
    "name": "Guest 1001",                  # guest name (display only)
    "room": "402",                         # room number
    "preferences": {
        "dietary_restrictions": ["no-peanuts"],  # example preference: avoid peanuts
        "preferred_time": None
    },
    "conversation": [],                    # will hold conversation messages
    "current_context": {}                  # will hold multi-turn state
}

# Insert guest into DB
guests_col.insert_one(guest_doc)

# Print completion note for user
print("Database seeded: menu items and sample guest inserted.")
