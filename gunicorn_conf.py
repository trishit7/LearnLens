"""
EduCycle Production Gunicorn Configuration
Configures multi-worker Uvicorn concurrency, memory recycling, timeouts, and stdout/stderr logging.
"""

import os
import multiprocessing

# Worker calculation: dynamic scaling based on CPU cores, overridden by WEB_CONCURRENCY or WORKERS
cpu_cores = multiprocessing.cpu_count()
default_workers = max(2, min(4, cpu_cores * 2 + 1))
workers = int(os.getenv("WEB_CONCURRENCY", os.getenv("WORKERS", str(default_workers))))

# Worker class: Uvicorn's ASGI worker for asynchronous FastAPI execution
worker_class = "uvicorn.workers.UvicornWorker"

# Host & Port binding (binds to $PORT on Render, Railway, Koyeb, Heroku, Docker)
port = os.getenv("PORT", "8000")
host = os.getenv("HOST", "0.0.0.0")
bind = f"{host}:{port}"

# Networking & timeouts
backlog = int(os.getenv("GUNICORN_BACKLOG", "2048"))
timeout = int(os.getenv("GUNICORN_TIMEOUT", "120"))
keepalive = int(os.getenv("GUNICORN_KEEPALIVE", "5"))
graceful_timeout = int(os.getenv("GUNICORN_GRACEFUL_TIMEOUT", "30"))

# Worker memory hygiene: recycle workers after N requests to prevent leaks in 24/7 environments
max_requests = int(os.getenv("GUNICORN_MAX_REQUESTS", "5000"))
max_requests_jitter = int(os.getenv("GUNICORN_MAX_REQUESTS_JITTER", "200"))

# Production structured logging
loglevel = os.getenv("LOG_LEVEL", "info")
accesslog = "-"
errorlog = "-"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" (%(L)ss)'
