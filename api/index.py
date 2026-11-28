import os
import sys

# Vercel runs this file from api/, so add the project root (where bot.py
# lives) to the import path, then re-export the Flask app from bot.py.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot import app  # noqa: E402,F401  (Vercel looks for `app` here)
