"""
Vercel Serverless Function Entrypoint for LearnLens FastAPI Backend.
Routes requests on Vercel to the core FastAPI application in main.py,
handling path normalization across Vercel rewrite bridges.
"""

import sys
import os

# Ensure project root directory is on the Python path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from main import app as fastapi_app


async def app(scope, receive, send):
    if scope["type"] == "http":
        headers = {k.decode("latin1"): v.decode("latin1") for k, v in scope.get("headers", [])}
        path = scope.get("path", "")
        query_string = scope.get("query_string", b"").decode("latin1")
        
        # 1. Direct path resolution from query parameter (_vpath injected by vercel.json)
        if "_vpath=" in query_string:
            import urllib.parse
            parsed_qs = urllib.parse.parse_qs(query_string)
            if "_vpath" in parsed_qs:
                sub = parsed_qs["_vpath"][0].strip("/")
                if sub in ("healthz", "docs", "openapi.json"):
                    path = f"/{sub}"
                else:
                    path = f"/api/{sub}"

        # 2. Fallback keyword matching if _vpath wasn't present
        elif "global" in path or "global" in query_string:
            path = "/api/global"
        elif "countries" in path or "countries" in query_string:
            path = "/api/countries"
        elif "simulate" in path or "simulate" in query_string:
            path = "/api/simulate"
        elif "contact" in path or "contact" in query_string:
            path = "/api/contact"
        elif "healthz" in path or "healthz" in query_string:
            path = "/healthz"

        scope = dict(scope)
        scope["path"] = path

    await fastapi_app(scope, receive, send)

