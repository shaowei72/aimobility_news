"""Read-only queries on the news database, shared by reader.py and the web app.

One definition of the rules both need (spec section 3.2):
- the database is opened read-only, never through db.connect();
- the "content day" of an item is in local time;
- when an article appears in several pipeline runs, the latest run wins;
- an AI Daily Brief episode uses its preferred story-set model (openai first);
- story URLs are built as aidailybrief.story_articles() builds them.

Standard library only, and no imports from the rest of the package, so the
reader stays standalone (spec decision 5).
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

# ------------------------------------------------------------
# Locations and constants
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = PROJECT_ROOT / "output" / "db" / "news.db"     # config.DB_FILE
AIDB_SOURCE = "AI Daily Brief"                               # aidailybrief.AIDB_SOURCE


# ------------------------------------------------------------
# Connection and dates
# ------------------------------------------------------------

def connect_read_only(path: Path) -> sqlite3.Connection:
    if not path.exists():
        raise SystemExit(f"Database not found: {path}")
    conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn

def local_day(iso: str | None) -> str | None:
    # Stored timestamps are ISO 8601 UTC; the day is in local time
    if not iso:
        return None
    dt = datetime.fromisoformat(iso)
    return (dt.astimezone() if dt.tzinfo else dt).date().isoformat()


# ------------------------------------------------------------
# ITS articles
# ------------------------------------------------------------

def load_its_rows(conn: sqlite3.Connection, include_all: bool) -> list[sqlite3.Row]:
    """ITS articles of pipeline runs, one row per article from its latest
    run. Only published articles unless include_all."""
    published_only = "" if include_all else "AND d.published = 1"
    rows = conn.execute(
        f"""
        SELECT d.run_id, d.digest_status, d.published,
               a.title, a.url, a.source, a.published_at,
               s.scored_by, s.total_score, s.transport_score, s.ai_score, s.gis_score,
               s.transport_reason, s.ai_reason, s.gis_reason, s.error AS scoring_error,
               m.title_en, m.summary, m.why_it_matters, m.error AS summary_error
        FROM digest_items d
        JOIN runs r       ON r.run_id = d.run_id
        JOIN articles a   ON a.id = d.article_id
        LEFT JOIN scores s    ON s.id = d.score_id
        LEFT JOIN summaries m ON m.id = d.summary_id
        WHERE r.kind LIKE 'pipeline%' AND a.source <> ? {published_only}
        ORDER BY d.run_id DESC
        """,
        (AIDB_SOURCE,),
    ).fetchall()

    latest, seen = [], set()
    for row in rows:
        if row["url"] not in seen:
            seen.add(row["url"])
            latest.append(row)
    return latest

def latest_pipeline_run(conn: sqlite3.Connection) -> sqlite3.Row | None:
    """The most recent pipeline run (spec BR-1), or None if there is none."""
    return conn.execute(
        """
        SELECT run_id, started_at, code_version, settings
        FROM runs WHERE kind LIKE 'pipeline%'
        ORDER BY run_id DESC LIMIT 1
        """
    ).fetchone()


def load_run_items(conn: sqlite3.Connection, run_id: str) -> list[sqlite3.Row]:
    """The ITS articles one run published, in digest order (spec BR-2, as
    ranking.digest_order()): qualified, then notable with roundups last,
    each group highest total first."""
    return conn.execute(
        """
        SELECT d.digest_status, a.id, a.title, a.url, a.source, a.published_at,
               s.total_score, s.transport_score, s.ai_score, s.gis_score, s.article_type,
               m.title_en, m.summary, m.why_it_matters, m.error AS summary_error
        FROM digest_items d
        JOIN articles a       ON a.id = d.article_id
        LEFT JOIN scores s    ON s.id = d.score_id
        LEFT JOIN summaries m ON m.id = d.summary_id
        WHERE d.run_id = ? AND d.published = 1 AND a.source <> ?
        ORDER BY d.digest_status <> 'qualified',
                 COALESCE(s.article_type = 'roundup', 0),
                 s.total_score DESC
        """,
        (run_id, AIDB_SOURCE),
    ).fetchall()


# ------------------------------------------------------------
# One article (spec 5.3, A2)
# ------------------------------------------------------------

def load_article(conn: sqlite3.Connection, article_id: int) -> sqlite3.Row | None:
    """The article itself (header and text), or None if there is no such id."""
    return conn.execute(
        """
        SELECT id, url, title, source, published_at, summary, content
        FROM articles
        WHERE id = ?
        """,
        (article_id,),
    ).fetchone()



def load_latest_summary(conn: sqlite3.Connection, article_id: int) -> sqlite3.Row | None:
    """The newest digest summary of the article (5.3 item 2), or None."""
    return conn.execute(
        """
        SELECT title_en, summary, why_it_matters, summarised_by, summarised_at, error
        FROM summaries
        WHERE article_id = ?
        ORDER BY summarised_at DESC
        LIMIT 1
        """,
        (article_id,),
    ).fetchone()


def load_latest_score(conn: sqlite3.Connection, article_id: int) -> sqlite3.Row | None:
    """The newest score of the article (5.3 item 3, the basic panel; the
    classification explanation is Slice 6, D2), or None."""
    return conn.execute(
        """
        SELECT scored_by, scored_at, code_version, text_label,
               transport_score, transport_reason, ai_score, ai_reason,
               gis_score, gis_reason, total_score, error
        FROM scores
        WHERE article_id = ?
        ORDER BY scored_at DESC
        LIMIT 1
        """,
        (article_id,),
    ).fetchone()


def load_article_runs(conn: sqlite3.Connection, article_id: int) -> list[sqlite3.Row]:
    """Run history (5.3 item 4): one row per pipeline run that saw the
    article, newest first."""
    return conn.execute(
        """
        SELECT d.run_id, d.digest_status, d.published, d.section, s.total_score
        FROM digest_items d
        JOIN runs r        ON r.run_id = d.run_id
        LEFT JOIN scores s ON s.id = d.score_id
        WHERE d.article_id = ? AND r.kind LIKE 'pipeline%'
        ORDER BY d.run_id DESC
        """,
        (article_id,),
    ).fetchall()


# ------------------------------------------------------------
# AI Daily Brief
# ------------------------------------------------------------

def load_run_aidb(conn: sqlite3.Connection, run_id: str) -> list[sqlite3.Row]:
    """All AI Daily Brief stories one run saw, published or not (spec BR-5),
    in AI-headline order (as ranking.select_ai_headlines()): highest AI
    score first, then total. The text (summary, key points, time window) is
    not here: it is in the episode's story set, matched by URL."""
    return conn.execute(
        """
        SELECT d.digest_status, d.published, a.title, a.url, a.published_at,
               s.ai_score, s.total_score
        FROM digest_items d
        JOIN articles a    ON a.id = d.article_id
        LEFT JOIN scores s ON s.id = d.score_id
        WHERE d.run_id = ? AND a.source = ?
        ORDER BY s.ai_score DESC, s.total_score DESC
        """,
        (run_id, AIDB_SOURCE),
    ).fetchall()


def load_episode_rows(conn: sqlite3.Connection, episode_date: str) -> list[sqlite3.Row]:
    """Status of every story of one episode (spec AS-1): one row per AIDB
    article of that day, from the latest pipeline run that saw it.
    Columns: url, digest_status, published, section, ai_score, total_score."""
    rows = conn.execute(
        """
        SELECT d.run_id, d.digest_status, d.published, d.section,
               a.url, a.source, a.published_at,
               s.ai_score, s.total_score
        FROM digest_items d
        JOIN runs r       ON r.run_id = d.run_id
        JOIN articles a   ON a.id = d.article_id
        LEFT JOIN scores s    ON s.id = d.score_id
        WHERE r.kind LIKE 'pipeline%' AND a.source = ? AND a.published_at LIKE ?
        ORDER BY d.run_id DESC
        """,
        (AIDB_SOURCE, f"{episode_date}%"),
    ).fetchall()

    latest, seen = [], set()
    for row in rows:
        if row["url"] not in seen:
            seen.add(row["url"])
            latest.append(row)
    return latest



def load_episodes(conn: sqlite3.Connection, since: str, until: str, model: str) -> list[dict]:
    """One story set per episode. Prefers a set whose model starts with
    `model` (e.g. "openai"), otherwise the most recently saved."""
    rows = conn.execute(
        """
        SELECT e.date, e.url, e.title, e.lead, s.model, s.saved_at, s.result
        FROM aidb_episodes e JOIN aidb_story_sets s ON s.episode_date = e.date
        WHERE e.date BETWEEN ? AND ?
        ORDER BY e.date DESC, (s.model LIKE ? || '%') DESC, s.saved_at DESC
        """,
        (since, until, model),
    ).fetchall()

    episodes, seen = [], set()
    for row in rows:
        if row["date"] in seen:
            continue
        seen.add(row["date"])
        episodes.append({**dict(row), "result": json.loads(row["result"])})
    return episodes


def story_urls(stories: list[dict]) -> list[str]:
    # Same rule as aidailybrief.story_articles(), so the URLs match the
    # articles (and their scores) in the database
    urls, seen = [], set()
    for story in stories:
        url = story["url"]
        if "#" not in url or url in seen:
            url = f"{url.split('#')[0]}#{story['id']}"
        seen.add(url)
        urls.append(url)
    return urls


def ai_score(conn: sqlite3.Connection, url: str, model: str) -> int | None:
    # Latest successful score, preferring the model that wrote the story set
    row = conn.execute(
        """
        SELECT s.ai_score FROM scores s JOIN articles a ON a.id = s.article_id
        WHERE a.url = ? AND s.error IS NULL
        ORDER BY (s.scored_by = ?) DESC, s.id DESC LIMIT 1
        """,
        (url, model),
    ).fetchone()
    return row["ai_score"] if row else None

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
if __name__ == "__main__":
    print("Web query interface")
