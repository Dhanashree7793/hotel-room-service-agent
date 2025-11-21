Hotel Room Service Order Agent

## 🎥 Demo Video (Loom Recording)

Watch the full walkthrough of the project here:

Link :  https://www.loom.com/share/27179075bb494f1c9c7eb2f3bfd3b330


AI Engineer Assignment — 2025

This project implements an intelligent Room Service Order Agent that understands natural language orders, resolves ambiguity, handles dietary restrictions, checks menu availability, retains conversational context, and manages realistic hotel room service workflows using FastAPI + Gemini + MongoDB.

This assignment is built according to the specifications provided.

## 1. Tech Stack

Python 3.10

FastAPI (API service)

Gemini 2.5 Flash via google-genai SDK

MongoDB (menu + guest conversation history)

Uvicorn (ASGI server)

Pydantic (request validation)

dotenv (environment variables)

## 2. Key Features (As Required in Assignment)
Natural language order processing

Uses Gemini LLM to interpret user messages.

Handles dietary preferences

Detects conflicts and suggests alternatives.

Multi-turn conversations

Clarification questions, confirmations, order follow-ups.

Manages real hospitality constraints

unavailable items

allergy conflicts

missing information

realistic confirmations

Context retention (stored in MongoDB)

Conversation, preferences, pending order flow.

End-to-end room service flow

Order → Clarify → Validate → Confirm → Place Order.

## 3. Architecture Overview

The system follows a modular architecture:

FastAPI → Agent Engine → Gemini LLM → Validation Logic → MongoDB → Response

Components:
File	Responsibility
app.py	FastAPI endpoints
agent.py	LLM parsing, business logic, context & confirmation flow
db.py	MongoDB connection + collections
models.py	Pydantic request schemas
utils.py	Price, availability, formatting helpers
db_seed.py	Populate menu + sample guest
conversation_flows.md	4 example conversation flows
design_doc.md	Full architecture and design explanation

For full architecture details:
 See design_doc.md

## 4. Project Setup
### Step 1 — Create Virtual Environment
py -3.10 -m venv .venv
.venv\Scripts\activate

### Step 2 — Install Requirements
pip install --upgrade pip
pip install -r requirements.txt

### Step 3 — Setup Environment Variables

Create a .env file:

GEMINI_API_KEY=YOUR_KEY_HERE
MONGODB_URI=mongodb://localhost:27017
PORT=8000

### Step 4 — Seed Database
python db_seed.py


You should see:

Database seeded: menu items and sample guest inserted.

## 5. Running the API Server
uvicorn app:app --host 0.0.0.0 --port 8000


API runs at:

 http://localhost:8000

Swagger UI at:
 http://localhost:8000/docs

## 6. API Endpoints
### POST /message

Main endpoint for guest messages.

Request body:
{
  "guest_id": "guest_1001",
  "text": "I want a club sandwich"
}

### POST /guest/create

Create a guest profile.

### GET /guest/{guest_id}

Fetch guest details + history.

### GET /

Health check.

## 7. How to Test in Swagger

Start server

Visit http://localhost:8000/docs

Open POST /message

Click Try it out

Enter:

{
  "guest_id": "guest_1001",
  "text": "I want a club sandwich"
}


Execute

The agent will respond with summary, price, or clarifying question.

## 8. Conversation Flow Examples

Full examples available in:

conversation_flows.md

Contains:

simple order

dietary restriction handling

ambiguous query

unavailable item

## 9. Video Demonstration Guide (5–7 minutes)

Your submission video must show:

🔹 1. Project folder structure
🔹 2. Running MongoDB (mongosh)
🔹 3. Menu & guest documents in DB
🔹 4. Running FastAPI
🔹 5. Swagger UI
🔹 6. 4 conversation flows
🔹 7. Explanation of:

dietary handling

ambiguity resolution

constraint checks

context retention

Gemini integration

## 10. Submission

Upload your project to GitHub:

hotel-room-service-agent


Include:

source code

design_doc.md

conversation_flows.md

video.mp4 (compressed)

Then email the link to the interview team.

## 11. Author

Dhanashree Meshram
AI/ML Engineer — Assignment Project

