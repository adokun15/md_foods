import os

MONIEPOINT_TOKEN = os.getenv("MONIEPOINT_TOKEN")

if not MONIEPOINT_TOKEN:
    raise ValueError("Moniepoint token is missing")