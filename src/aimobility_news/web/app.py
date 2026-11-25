"""The FastAPI application: routes that turn URLs into pages.

Run with: uv run python -m aimobility_news.web   (see __main__.py)
"""
import json
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .queries import DEFAULT_DB, connect_read_only, latest_pipeline_run, load_run_items

WEB_DIR = Path(__file__).parent

app = FastAPI(title="AI Mobility News")
# /static/style.css is served straight from the static/ folder
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
templates = Jinja2Templates(directory=WEB_DIR / "templates")


# ------------------------------------------------------------
# Template filters: {{ value | name }} in a template calls these
# ------------------------------------------------------------

def local_time(iso: str | None) -> str:
    """ISO 8601 UTC timestamp -> "5 Nov 09:12" in local time."""
    if not iso:
        return ""
    dt = datetime.fromisoformat(iso)
    if dt.tzinfo:
        dt = dt.astimezone()
    return f"{dt.day} {dt:%b %H:%M}"

templates.env.filters["local_time"] = local_time


# ------------------------------------------------------------
# Routes
# ------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def home_page(request: Request):
    """The latest pipeline run's briefing (spec 5.1, BR-1)."""
    conn = connect_read_only(DEFAULT_DB)
    try:
        run = latest_pipeline_run(conn)
        items = load_run_items(conn, run["run_id"])
    finally:
        conn.close()

    # run_id is "YYYY-MM-DD HH:MM:SS" in local time
    run_time = datetime.fromisoformat(run["run_id"])
    model = json.loads(run["settings"] or "{}").get("models", {}).get("scoring", "")

    # Split into the two briefing sections; the query already gives digest order.
    qualified = []
    notable = []
    for item in items:
        if item["digest_status"] == "qualified":
            qualified.append(item)
        elif item["digest_status"] == "notable":
            notable.append(item)

    return templates.TemplateResponse(
        request,
        "briefing.html",
        {
            "heading": f"{run_time:%A} {run_time.day} {run_time:%B %Y}",
            "run_time": f"{run_time:%H:%M}",
            "model": model,
            "qualified": qualified,
            "notable": notable,
        },
    )
