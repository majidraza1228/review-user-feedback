"""Entry point for a web host. Locally, run python app.py instead."""

import os

from app import app as application
from app import init_db

data_dir = os.path.dirname(os.path.abspath(application.config['DATABASE']))
if not os.path.isdir(data_dir):
    raise SystemExit(
        f'FeedbackLoop did not start: {data_dir} does not exist. '
        f'Attach a volume mounted at {data_dir} so reviews are kept. See docs/HOSTING.md'
    )

init_db()
