# models.py
# Pydantic models used by FastAPI for request/response validation.

from pydantic import BaseModel            # base class for models
from typing import List, Optional, Dict   # typing helpers

# Input model for guest messages
class MessageIn(BaseModel):
    guest_id: str                          # unique id for guest (string)
    text: str                              # free-text message from guest

# Model to create guest profile
class GuestCreate(BaseModel):
    guest_id: str                          # id for guest to create
    name: Optional[str] = None             # optional guest name
    room: Optional[str] = None             # optional room number
    preferences: Optional[Dict] = None     # optional preferences dict

# Order summary returned after confirmation
class OrderSummary(BaseModel):
    items: List[str]                       # simple list of ordered item descriptions
    total: float                           # total price
    eta_minutes: Optional[int] = None      # estimated minutes for delivery
