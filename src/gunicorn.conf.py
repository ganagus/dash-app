"""Gunicorn configuration for serving the Dash WSGI app in production."""

import multiprocessing
import os

bind = f"0.0.0.0:{os.getenv('PORT', '8050')}"
workers = int(os.getenv("WEB_CONCURRENCY", multiprocessing.cpu_count() * 2 + 1))
threads = int(os.getenv("WEB_THREADS", "2"))
timeout = int(os.getenv("WEB_TIMEOUT", "60"))
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "info")
