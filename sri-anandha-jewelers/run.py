"""Local development and Windows Waitress runner."""

from __future__ import annotations

import os
import sys

from app import create_app
from app.config import Config

app = create_app(Config)

if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5000"))
    if sys.platform == "win32" and os.getenv("FLASK_DEBUG", "0") != "1":
        try:
            from waitress import serve

            print(f"Serving Sri Anandha Jewelers on http://{host}:{port} (Waitress)")
            serve(app, host=host, port=port)
        except ImportError:
            app.run(host=host, port=port, debug=False)
    else:
        app.run(host=host, port=port, debug=os.getenv("FLASK_DEBUG", "0") == "1")
