"""
agent.py
Hotel Room-Service Agent – Gemini LLM Orchestration

This module handles:
- Multi-turn conversation
- Order parsing using Gemini (strict JSON, no hallucinations)
- Clarification questions
- Order validation with menu + dietary preferences
- Final confirmation and placement of order
"""

import os
import json
from db import guests_col
from google import genai
from utils import now_iso, pretty_currency
from order_processor import validate_order, place_order


# ---------------------------------------------------------------------
# INITIALIZE GEMINI CLIENT
# ---------------------------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else genai.Client()


# ---------------------------------------------------------------------
# BASIC DB HELPERS
# ---------------------------------------------------------------------

def log_guest_message(guest_id: str, role: str, text: str):
    """
    Append a message into the guest’s conversation history.

    Args:
        guest_id: Guest identifier
        role: "guest" or "agent"
        text: Text content of the message
    """
    guests_col.find_one_and_update(
        {"_id": guest_id},
        {"$push": {"conversation": {
            "role": role,
            "text": text,
            "timestamp": now_iso()
        }}},
        upsert=True
    )


def get_guest(guest_id: str):
    """
    Retrieve or create a guest document.

    Returns:
        Guest dictionary from MongoDB.
    """
    guest = guests_col.find_one({"_id": guest_id})

    # Create new guest profile if absent
    if not guest:
        guest = {
            "_id": guest_id,
            "conversation": [],
            "preferences": {},
            "current_context": {}
        }
        guests_col.insert_one(guest)

    return guest


# ---------------------------------------------------------------------
# STRICT MENU-SAFE LLM PARSING (Prevents hallucinated items like waffles)
# ---------------------------------------------------------------------

def parse_order_with_gemini(user_text: str, guest_profile: dict):
    """
    Uses Gemini to parse the incoming message into **strict JSON**.
    Ensures:
      - Only valid menu items are allowed
      - Unknown items go into ambiguities[]
      - Output is ALWAYS JSON (never natural language)

    Returns:
        dict: Parsed order JSON
    """

    # Fetch menu list from DB → used to prevent hallucinations
    menu_items = [i["name"] for i in guests_col.database["menu"].find({}, {"name": 1})]
    menu_json = json.dumps(menu_items)

    # LLM instruction
    prompt = f"""
You are a hotel room-service order parser.

STRICT RULES:
- You must output ONLY JSON. No natural text.
- You must NOT hallucinate items.
- The allowed menu items are ONLY: {menu_json}
- If user asks something NOT in menu → add to "ambiguities".
- Respect dietary preferences.

JSON Schema to follow EXACTLY:

{{
  "requested_items": [
      {{
        "name": "<exact item name>",
        "qty": 1,
        "raw_text": "<copied original phrase>"
      }}
  ],
  "dietary_preferences": [],
  "time_requested": null,
  "special_requests": "",
  "ambiguities": []
}}

USER MESSAGE: \"\"\"{user_text}\"\"\"  
GUEST PROFILE: {json.dumps(guest_profile.get('preferences', {}))}

Return ONLY valid JSON.
"""

    # Call Gemini
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    text_out = getattr(response, "text", None) or str(response)

    # Attempt strict JSON parsing
    try:
        return json.loads(text_out)
    except:
        # If model produces mixed text → extract JSON substring
        import re
        m = re.search(r"\{.*\}", text_out, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except:
                pass

    # Final fallback
    return {
        "requested_items": [],
        "dietary_preferences": [],
        "time_requested": None,
        "special_requests": "",
        "ambiguities": ["Could not parse. Please rephrase."]
    }


# ---------------------------------------------------------------------
# MAIN MESSAGE PROCESSOR (Multi-turn flow)
# ---------------------------------------------------------------------

def handle_message(guest_id: str, message: str):
    """
    Main entrypoint for processing every guest message.
    Handles:
    - New messages
    - Multi-turn clarification follow-ups
    - Validation and confirmation

    Returns:
        dict response with "reply" and "action"
    """

    # Store guest message
    log_guest_message(guest_id, "guest", message)

    # Load guest profile
    guest = get_guest(guest_id)
    ctx = guest.get("current_context", {})

    # --------------------------------------------------------------
    # CASE 1: USER IS ANSWERING A CLARIFICATION QUESTION
    # --------------------------------------------------------------
    if ctx.get("awaiting_clarification"):
        previous_parsed = ctx.get("parsed", {})

        merge_prompt = f"""
We previously parsed this order:
{json.dumps(previous_parsed)}

Guest clarification: \"\"\"{message}\"\"\".

Update the JSON accordingly.
Return ONLY JSON, nothing else.
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=merge_prompt
        )

        text_out = getattr(response, "text", None) or str(response)

        try:
            parsed = json.loads(text_out)
        except:
            parsed = previous_parsed  # fallback

    # --------------------------------------------------------------
    # CASE 2: NEW USER MESSAGE → NORMAL PARSING
    # --------------------------------------------------------------
    else:
        parsed = parse_order_with_gemini(message, guest)

    # Save parsed structure in DB
    guests_col.find_one_and_update(
        {"_id": guest_id},
        {"$set": {
            "current_context.parsed": parsed,
            "current_context.last_update": now_iso()
        }},
        upsert=True
    )

    # --------------------------------------------------------------
    # VALIDATION OF PARSED ORDER
    # --------------------------------------------------------------
    validation = validate_order(parsed, guest)

    clarifications = parsed.get("ambiguities", []) or []

    # Missing menu items → ask for clarification
    for mi in validation.get("missing_items", []):
        req = mi["requested"]["name"]
        clarifications.append(
            f"I couldn't find '{req}' on the menu. Please choose an available item."
        )

    # Dietary conflicts → ask replacement
    for c in validation.get("conflicts", []):
        item = c["menu_item"]["name"]
        clarifications.append(
            f"'{item}' conflicts with your dietary preference ({', '.join(c['conflicts'])}). Should I replace it?"
        )

    # --------------------------------------------------------------
    # RETURN CLARIFICATION QUESTIONS (if required)
    # --------------------------------------------------------------
    if clarifications:
        guests_col.find_one_and_update(
            {"_id": guest_id},
            {"$set": {
                "current_context.awaiting_clarification": True,
                "current_context.clarification_questions": clarifications
            }},
            upsert=True
        )

        reply = "I need a quick clarification:\n" + "\n".join(f"- {q}" for q in clarifications)
        log_guest_message(guest_id, "agent", reply)

        return {"reply": reply, "action": "clarify"}

    # --------------------------------------------------------------
    # NO CLARIFICATION → SUMMARIZE ORDER + ASK CONFIRMATION
    # --------------------------------------------------------------
    ordered_str = []
    total = 0

    for it in validation.get("items", []):
        mi = it["menu_item"]
        qty = it["qty"]
        ordered_str.append(f"{qty} x {mi['name']}")
        total += mi["price"] * qty

    # If nothing valid → suggest alternatives
    if not ordered_str:
        suggestions = validation.get("suggestions", [])
        reply = "I couldn't identify any valid items. You may try:\n" + \
                "\n".join(f"- {s['name']}" for s in suggestions)
        log_guest_message(guest_id, "agent", reply)
        return {"reply": reply, "action": "suggest"}

    # Build summary for user confirmation
    summary = (
        f"I have: {', '.join(ordered_str)}. "
        f"Total {pretty_currency(total)}. "
        f"Reply 'yes' to confirm."
    )

    # Save confirmation state
    guests_col.find_one_and_update(
        {"_id": guest_id},
        {"$set": {
            "current_context.awaiting_confirmation": True,
            "current_context.validation": validation,
            "current_context.parsed": parsed
        }},
        upsert=True
    )

    log_guest_message(guest_id, "agent", summary)

    return {
        "reply": summary,
        "action": "confirm",
        "order_summary": {"items": ordered_str, "total": total}
    }


# ---------------------------------------------------------------------
# FINAL ORDER CONFIRMATION HANDLER
# ---------------------------------------------------------------------

def handle_confirmation_or_yes(guest_id: str, message: str):
    """
    Handles user saying “yes”, “confirm”, “place order”, etc.

    Returns:
        dict if processed, or None to continue normal flow.
    """

    msg = message.strip().lower()
    guest = get_guest(guest_id)
    ctx = guest.get("current_context", {})

    # Only act if we were waiting for confirmation
    if ctx.get("awaiting_confirmation") and msg in ["yes", "y", "confirm", "place order", "ok"]:
        
        parsed = ctx["parsed"]
        validation = ctx["validation"]

        # Final order placement
        result = place_order(
            guest_id,
            validation,
            time_requested=parsed.get("time_requested")
        )

        reply = (
            f"Order placed! Order ID: {result['order_id']}. "
            f"Total {pretty_currency(result['total'])}. "
            f"ETA {result['eta_minutes']} minutes."
        )

        log_guest_message(guest_id, "agent", reply)

        # Clear conversation context
        guests_col.update_one({"_id": guest_id}, {"$set": {"current_context": {}}})

        return {"reply": reply, "action": "placed"}

    return None
