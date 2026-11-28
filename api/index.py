import os
import sys
from urllib.parse import parse_qsl, urlencode

# Vercel runs this file from api/, so add the project root (where bot.py
# lives) to the import path, then re-export the Flask app from bot.py.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot import app  # noqa: E402,F401  (Vercel looks for `app` here)


class VercelRewriteMiddleware:
    """Restore the original request path after Vercel's rewrite.

    vercel.json rewrites every path to /api/index, so Flask would only
    ever see "/api/index" (404). The rewrite now passes the original
    path as ?path=<original>, and this middleware puts it back into
    PATH_INFO before Flask routes the request. A direct /api/index
    request (no ?path=) is treated as the root path.
    """

    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        query = environ.get("QUERY_STRING", "")
        params = parse_qsl(query, keep_blank_values=True)
        path_param = None
        remaining = []
        for key, value in params:
            if key == "path" and path_param is None:
                path_param = value
            else:
                remaining.append((key, value))
        if path_param is not None:
            environ["PATH_INFO"] = "/" + path_param.lstrip("/")
            environ["QUERY_STRING"] = urlencode(remaining)
        elif environ.get("PATH_INFO", "").startswith("/api/index"):
            rest = environ["PATH_INFO"][len("/api/index"):]
            environ["PATH_INFO"] = rest if rest.startswith("/") else "/"
        return self.wsgi_app(environ, start_response)


app.wsgi_app = VercelRewriteMiddleware(app.wsgi_app)
