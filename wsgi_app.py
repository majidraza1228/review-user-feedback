"""Entry point for a web host. Locally, run python app.py instead."""

from app import app as application
from app import init_db

init_db()
