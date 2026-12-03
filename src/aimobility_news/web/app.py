"""The FastAPI application: routes that turn URLs into pages.

Run with: uv run python -m aimobility_news.web   (see __main__.py)
"""
import json
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .queries import (
    DEFAULT_DB,
    connect_read_only,
    latest_pipeline_run,
    load_article,
    load_article_runs,
    load_episode_rows,
    load_episodes,
    load_latest_score,
    load_latest_summary,
    load_run_aidb,
    load_run_items,
    story_urls,
)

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
# AI Daily Brief: join the run's digest rows to the story-set text
# ------------------------------------------------------------

def aidb_items(conn, run_id: str, model: str) -> tuple[list[dict], list[dict]]:
    """(headlines, episodes) for one run (spec BR-5).

    headlines: the published AI headlines, in AI-headline order.
    episodes:  the episodes the run saw, each with all its stories
               (for the "nothing reached the threshold" state).
    Each story dict holds the row's title/score plus the story set's text.
    """
    rows = load_run_aidb(conn, run_id)
    if not rows:
        return [], []

    # Episode date = the article's published day (stored as YYYY-MM-DDT23:59:59Z)
    dates = sorted({row["published_at"][:10] for row in rows})
    # Prefer the story set written by the run's scoring provider ("ollama", "openai")
    episodes = load_episodes(conn, dates[0], dates[-1], model.split(":")[0])
    episodes = [ep for ep in episodes if ep["date"] in dates]

    # Index every story by its URL, remembering which episode it came from.
    # story_urls() rebuilds the URLs exactly as the pipeline stored them.
    by_url = {}
    for ep in episodes:
        stories = ep["result"]["stories"]
        for url, story in zip(story_urls(stories), stories):
            by_url[url] = (ep, story)

    headlines = []
    for ep in episodes:
        ep["items"] = []

    for row in rows:
        # A row whose story is not in the loaded story sets (e.g. split by
        # another model) has no text to show: skip it rather than crash.
        found = by_url.get(row["url"])
        if found is None:
            continue
        ep, story = found

        item = {
            "title":         row["title"],
            "url":           row["url"],
            "ai_score":      row["ai_score"],
            "published":     row["published"],
            "window":        story["window"],             # {"start", "end"}
            "summary":       story.get("summary") or {},  # {"headline", "summary", "key_points"}
            "episode_url":   ep["url"],
            "episode_date":  ep["date"],                  # for url_for('aidb_episode_page')
            "episode_title": ep["title"],
        }
        ep["items"].append(item)  # every story, for the episode view
        if item["published"]:     # 1/0 from digest_items.published
            headlines.append(item)

    return headlines, episodes


def episode_stories(episode: dict, rows: list) -> list[dict]:
    """Every story of one episode's story set, in episode order, with its
    status from load_episode_rows() joined on by URL (spec AS-1)."""
    status_by_url = {row["url"]: row for row in rows}
    stories = episode["result"]["stories"]

    items = []
    for url, story in zip(story_urls(stories), stories):
        row = status_by_url.get(url)  # None: the story set has it, no run scored it
        items.append({
            "id":            story["id"],             # "headlines-1": the story's URL key (AS-2, later)
            "section":       story.get("section", ""),
            "title":         story["title"],
            "window":        story["window"],
            "summary":       story.get("summary") or {},
            "ai_score":      row["ai_score"] if row else None,
            "digest_status": row["digest_status"] if row else None,
            "published":     row["published"] if row else 0,
        })
    return items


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
        model = json.loads(run["settings"] or "{}").get("models", {}).get("scoring", "")
        headlines, episodes = aidb_items(conn, run["run_id"], model)
    finally:
        conn.close()

    # run_id is "YYYY-MM-DD HH:MM:SS" in local time
    run_time = datetime.fromisoformat(run["run_id"])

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
            "headlines": headlines,
            "episodes": episodes,
        },
    )

@app.get("/article/{article_id}", response_class=HTMLResponse)
def article_page(request: Request, article_id: int):
    """Everything known about one ITS article (spec 5.3, A2)."""
    conn = connect_read_only(DEFAULT_DB)
    try:
        article = load_article(conn, article_id)
    
        if article is None:
            raise HTTPException(
                status_code=404,
                detail="Article not found"
            )
        else:
            summary = load_latest_summary(conn, article_id)
            score = load_latest_score(conn, article_id)
            runs = load_article_runs(conn, article_id)
    finally:
        conn.close()

    return templates.TemplateResponse(
        request,
        "article.html",
        {
            "article": article,
            "summary": summary,
            "score": score,
            "runs": runs,
            "latest": runs[0] if runs else None,  # status badges (5.3 item 1)
        },
    )

@app.get("/aidb/{episode_date}", response_class=HTMLResponse)
def aidb_episode_page(request: Request, episode_date: date):
    """One AI Daily Brief episode with all its stories (spec 5.4, AS-1)."""
    day = str(episode_date)  # date -> "2026-12-01", the form the DB stores
    conn = connect_read_only(DEFAULT_DB)
    try:
        episodes = load_episodes(conn, day, day, "openai")
        if len(episodes) == 0:
            raise HTTPException(
                status_code=404,
                detail="Episode not found"
            )
        else:
            episode = episodes[0]
            rows = load_episode_rows(conn, day)
    finally:
        conn.close()

    return templates.TemplateResponse(
        request,
        "aidb_episode.html",
        {
            "episode": episode,
            "stories": episode_stories(episode, rows),
        },
    )
