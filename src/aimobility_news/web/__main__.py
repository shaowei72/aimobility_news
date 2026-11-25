"""Start the web server: uv run python -m aimobility_news.web

`python -m <package>` runs the package's __main__.py, the same way
`python -m aimobility_news.reader` runs reader.py.
"""
import uvicorn

from .app import app

HOST = "127.0.0.1"  # localhost only (spec section 10, decision 6)
PORT = 8000

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
