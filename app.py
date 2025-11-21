# app.py
# FastAPI server exposing endpoints for sending guest messages and creating guests.
# This is the entrypoint you run with Python in VS Code.

import os                                  # OS env var access
from fastapi import FastAPI, HTTPException  # FastAPI and exception helper
from models import MessageIn, GuestCreate  # Pydantic models
from agent import handle_message, handle_confirmation_or_yes, get_guest, log_guest_message  # agent functions
from db import guests_col                  # direct db access for create endpoint
from dotenv import load_dotenv             # loads .env
import uvicorn                              # ASGI server to run via python app.py

# Load .env into environment (so GEMINI_API_KEY, MONGODB_URI become accessible)
load_dotenv()

# Create FastAPI app instance
app = FastAPI(title="Hotel Room Service Agent")

# Health-check root
@app.get("/")
def root():
    # Simple endpoint to verify server is running
    return {"status": "ok", "service": "hotel-room-service-agent"}

# Endpoint to receive guest messages (main chat API)
@app.post("/message")
async def message(inp: MessageIn):
    # Try to handle an immediate yes/confirmation first (fast path)
    conf = handle_confirmation_or_yes(inp.guest_id, inp.text)
    if conf:
        # If confirmation flow handled, return its result
        return {"guest_id": inp.guest_id, **conf}
    # Otherwise, process message via LLM parsing and validation
    res = handle_message(inp.guest_id, inp.text)
    return {"guest_id": inp.guest_id, **res}

# Endpoint to create a new guest profile
@app.post("/guest/create")
def create_guest(g: GuestCreate):
    # Build document for insertion
    doc = {"_id": g.guest_id, "name": g.name or g.guest_id, "room": g.room or "", "preferences": g.preferences or {}, "conversation": [], "current_context": {}}
    try:
        # Insert new guest doc into guests collection
        guests_col.insert_one(doc)
    except Exception as e:
        # If insertion fails (e.g., duplicate), raise HTTP 400 with error details
        raise HTTPException(status_code=400, detail=str(e))
    # Return created document to client
    return {"ok": True, "guest": doc}

# Endpoint to fetch guest document and conversation history
@app.get("/guest/{guest_id}")
def guest_info(guest_id: str):
    # Query guest document by _id
    guest = guests_col.find_one({"_id": guest_id})
    if not guest:
        # If not found, raise 404
        raise HTTPException(status_code=404, detail="guest not found")
    # Return guest doc as JSON-able dict
    return {"guest": guest}

# If run directly (python app.py) launch uvicorn server
if __name__ == "__main__":
    # Read PORT from environment or default to 8000
    port = int(os.getenv("PORT", 8000))
    # Start uvicorn with reload disabled by default when running in production mode
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
    
    # To run url 
    #  http://127.0.0.1:8000
    #  http://localhost:8000
