Hotel Room Service Agent — Design & Architecture Document
1. Architecture Overview

The Hotel Room Service Agent is designed as a modular backend system using FastAPI, Gemini LLM, and MongoDB.
Its goal is to interpret natural language orders from guests, handle dietary preferences, resolve ambiguity, enforce real-world constraints, and maintain multi-turn conversational context.

The system follows a clean separation of concerns:

FastAPI → API layer

Gemini (google-genai) → NLU & order parsing

MongoDB → menu data + guest history + context

Python agent module → business logic, validation, clarification flow

2. System Components
2.1 FastAPI Application (app.py)

FastAPI provides:

POST /message — Main chat endpoint

POST /guest/create — Create guest

GET /guest/{guest_id} — Retrieve guest + history

GET / — Health check

Responsibilities:

Validate incoming JSON using Pydantic

Forward the request to agent logic

Manage confirmation flow

Return structured JSON responses

2.2 Agent Engine (agent.py)

The “intelligence” module:

Natural Language Understanding

Uses Gemini (gemini-2.5-flash) to extract:

item

quantity

missing details

dietary conflicts

ambiguity

Order Processing Logic

Handles:

Availability

Dietary restrictions

Ambiguity

Alternative suggestions

Multi-turn confirmations

Context Retention

Stores in MongoDB:

guest.current_context
guest.conversation
guest.preferences

2.3 Database Layer (db.py)

Manages MongoDB collections:

menu

guests

Stores:

Menu items

Guest history

Preferences

Current pending order

2.4 Models (models.py)

Pydantic input validators:

MessageIn

GuestCreate

Ensures consistent, validated API input.

2.5 Utilities (utils.py)

Helper module for:

Price calculation

Availability checks

Formatting

Summaries

2.6 Database Seeding (db_seed.py)

Populates:

Menu items

Sample guest data

Used for quick demo setup.

3. Core System Flow
User → /message → FastAPI → Agent → Gemini → Parsed meaning → Validation → MongoDB update → Reply

4. Context Retention

Each message updates:

guest.conversation[]


Pending order stored:

guest.current_context{}


Used for:

confirmation

clarification

multi-turn chat

5. Constraint Handling
Availability Check

Compare requested item with menu collection.

Dietary Restrictions

Detect conflict between:

guest.preferences
menu.contains

Ambiguity Handling

Gemini detects missing info → agent asks clarifying question.

Order Confirmation

Order placed only when guest says yes.

6. LLM Interaction Structure

Prompt → Gemini → structured interpretation → Python validation → Response.

7. Summary

This architecture:

Meets all assignment requirements

Handles multi-turn interactions

Uses LLM + MongoDB + FastAPI

Is clean, modular, and interview-ready