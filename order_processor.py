# order_processor.py
# Business logic for matching requested items to menu, validating against preferences,
# and placing orders into the orders collection.

from typing import Dict, Any, List         # typing hints
from db import menu_col, orders_col, guests_col  # db collections
from utils import now_iso                  # helper for timestamps
from pymongo import ReturnDocument         # helper to return updated documents

# Try to match a free-text name to menu entries using simple heuristics.
def find_menu_match(name_raw: str):
    # Normalize the input name to lower-case and strip whitespace
    name_raw = (name_raw or "").strip().lower()
    # First pass: exact id or substring in item name
    for m in menu_col.find():
        # if raw text equals the item id or is substring of the item's displayed name
        if name_raw == m["_id"].lower() or name_raw in m["name"].lower():
            return m
    # Second pass: token-level contains (very lightweight fuzzy fallback)
    for m in menu_col.find():
        for w in name_raw.split():
            if w and w in m["name"].lower():
                return m
    # No match found
    return None

# Validate the parsed order details against menu items and guest preferences.
def validate_order(parsed: Dict[str, Any], guest_profile: Dict[str, Any]) -> Dict[str, Any]:
    # Prepare result structure
    results = {"items": [], "missing_items": [], "conflicts": [], "suggestions": []}
    # Derive dietary preferences: prefer parsed dietary list, fallback to guest profile stored preferences
    prefs = parsed.get("dietary_preferences", []) or guest_profile.get("preferences", {}).get("dietary_restrictions", [])
    # Iterate requested items in parsed structure
    for it in parsed.get("requested_items", []):
        name = it.get("name", "")
        qty = it.get("qty", 1) or 1
        matched = find_menu_match(name)        # attempt to match menu item
        if not matched:
            # Record missing item if not found on menu
            results["missing_items"].append({"requested": it})
            continue
        if not matched.get("available", True):
            # Item exists but is currently unavailable
            results["missing_items"].append({"requested": it, "reason": "not_available", "menu_item": matched})
            continue
        # Check dietary conflicts using tags and ingredients
        conflicts = []
        tags = matched.get("diet_tags", []) + matched.get("ingredients", [])
        for p in prefs:
            pl = p.lower()
            # check peanut / nut conflicts
            if "peanut" in pl or "no-peanuts" in pl or "no_peanuts" in pl:
                if any("peanut" in str(t).lower() or "nut" in str(t).lower() for t in tags):
                    conflicts.append("peanut_conflict")
            # check vegan preference
            if "vegan" in pl:
                if "vegan" not in [t.lower() for t in matched.get("diet_tags", [])]:
                    conflicts.append("not_vegan")
            # check vegetarian preference
            if "vegetarian" in pl:
                if not any(t.lower() in ["vegetarian", "vegan"] for t in matched.get("diet_tags", [])):
                    conflicts.append("not_vegetarian")
        # Append validated item with any conflicts
        results["items"].append({"menu_item": matched, "qty": qty, "conflicts": conflicts})
        if conflicts:
            results["conflicts"].append({"menu_item": matched, "conflicts": conflicts})
    # If missing items found, prepare suggestions (top 3 available items)
    if results["missing_items"]:
        alt = list(menu_col.find({"available": True}).limit(3))
        results["suggestions"] = [{"name": a["name"], "_id": a["_id"]} for a in alt]
    return results

# Persist a placed order in orders collection and update guest record.
def place_order(guest_id: str, validated: Dict[str, Any], time_requested: str = None) -> Dict[str, Any]:
    # Build order items list and compute total
    items = []
    total = 0.0
    for it in validated.get("items", []):
        mi = it["menu_item"]
        qty = it["qty"]
        items.append({"id": mi["_id"], "name": mi["name"], "qty": qty, "price": mi.get("price", 0.0)})
        total += mi.get("price", 0.0) * qty
    # Create order document
    order = {
        "guest_id": guest_id,
        "items": items,
        "total": total,
        "time_requested": time_requested,
        "status": "placed",              # initial status
        "created_at": now_iso()
    }
    # Insert into orders collection
    res = orders_col.insert_one(order)
    # Update guest profile: attach last_order and clear current_context
    guests_col.find_one_and_update({"_id": guest_id},
                                  {"$set": {"current_context": {}, "last_order": order}},
                                  return_document=ReturnDocument.AFTER)
    # Compute a simple ETA: base 20 minutes + 5 minutes per item
    eta = 20 + sum(i["qty"] * 5 for i in items)
    # Return order metadata to caller
    return {"order_id": str(res.inserted_id), "total": total, "eta_minutes": eta}
