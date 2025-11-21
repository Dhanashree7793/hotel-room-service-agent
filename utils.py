# utils.py
# Small helper functions used across modules.

from datetime import datetime            # standard library datetime

# Return current UTC timestamp in ISO format (string)
def now_iso() -> str:
    # datetime.utcnow() gives current UTC time, .isoformat() converts to ISO string
    return datetime.utcnow().isoformat() + "Z"

# Format float to currency string like $12.34
def pretty_currency(v: float) -> str:
    # Format with two decimal digits and a dollar sign
    return f"${v:.2f}"
