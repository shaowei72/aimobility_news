# v0.6 learning progress

Slice plan and rhythm: `.claude/skills/build-slice/SKILL.md` (run `/build-slice`).

| Slice | Status | Mode | Notes |
|---|---|---|---|
| 0 — `web/queries.py` shared module | Committed 2026-11-07; learning log concepts done 2026-11-24, "Pitfalls" and "Explain it" sections pending | Scaffold | 5 tests in `tests/test_queries.py` |
| 1 — FastAPI hello + briefing (A1) | Done 2026-12-02 (parts 1-3; learning log reviewed) | Scaffold | Deps added: fastapi, uvicorn, jinja2, httpx (dev) |
| 2 — Detail pages (A2) | In progress: part 1 (/article/<id>) done 2026-12-02; part 2a (/aidb/<date>, AS-1) done 2026-12-03; AS-2 story page next | Scaffold | |
| 3 — Archive, catch-up (B3, A3) | — | | |
| 4 — FTS5 search (B1) | — | | |
| 5 — Facet filters (B2) | — | | |
| 6 — Near-misses, explanations (D1, D2) | — | | |
| 7 — Exit criterion | — | | |

## Resume point

Slice 0. The briefing covered: read-only connections and `sqlite3.Row`,
`?` placeholders vs f-strings in SQL, and splitting "load" (query) functions
from "render" (Markdown) functions.

**Scaffold written 2026-11-06** (uncommitted): `web/__init__.py`,
`web/queries.py` (TODO 1a-1e), TODO 2a-2b at the top of `reader.py`,
`tests/test_queries.py` (TODO 3a-3f; red until filled). Baseline reader
output saved in `output/slice0/before-all.md` and `before-its-all.md`
(`--since 2026-09-01 --until 2026-11-06`). **Next: the user fills the TODOs
in order 1 → 2 → 3, then Claude reviews.**

TODO 1 done and reviewed (2026-11-06). Learned: `parents[N]` counts from the
file's folder (fixed `[2]` → `[3]`); a `__main__` block calling an undefined
`main()` only fails when run; unused imports removed. Next: TODO 2 in
`reader.py`.

TODO 2 done and reviewed (2026-11-06). `reader.py` imports from
`.web.queries` (incl. `DEFAULT_DB`, so one definition); output identical to
the `output/slice0/before-*.md` baseline. Learned: `-m` sets `__package__`,
a direct-path run leaves it empty so relative imports fail; imports used
only in type hints still count as used. Next: TODO 3 in
`tests/test_queries.py`.

TODO 3a-3b done (2026-11-06). Fixture `its_db` builds 2 runs (`RUN1`,
`RUN2` constants), articles A/B/AIDB and 4 digest_items; 3b typed in from
Claude's code (user asked) but currently FAILS: the call is missing
`include_all=True` (TypeError: missing required argument). Fix that first. Learned: ERROR (fixture/setup broke) vs
FAILED (assert); a function without `return` returns None (why `add_run`
needs the ID in a variable first, while `add_article` returns the DB-made
id); reading a traceback up from the SQLite IntegrityError to the caller;
decorators (`@x` means `f = x(f)`); `db.session()` (creates schema,
migrates, commits) vs `connect_read_only()` (`mode=ro`, fails if missing);
list comprehensions. Optional: break 3b by flipping `ORDER BY d.run_id
DESC` to ASC, read the failure, undo.
**Resume: TODO 3c** (hint given: set comprehension of URLs), then 3d-3f,
then Slice 0 wrap-up (run-and-break, recap, learning log
`docs/learning/slice-00-queries.md`, commit if asked). Style nit pending:
spacing around `=`/commas in the fixture (maybe `ruff format`).

TODO 3b-3d done and reviewed (2026-11-07); 3 passed, 3e/3f still
placeholders. Learned: `TypeError` (wrong arguments: missing `include_all`)
vs `NameError` (`TRUE` instead of `True`); `sqlite3.Row` raises
`IndexError` for an unknown column (typo `degest_status`); a test that only
asserts absence passes on an empty result, so assert presence too (3c:
`urls == {A}`, proven by breaking `published = 1` → `= 2`); bracket shape
sets the type (`[...]` list, `{...}` set, a list never equals a string);
`!=` on sets vs `not in` for membership; copy-paste slip (`a1_rows`
asserted twice). `uv run pytest` runs the venv's launcher, same as
`uv run python -m pytest`. Did the break experiment (`DESC` → `ASC`, 3b
caught it). ruff is not installed (`uv add --dev ruff` if wanted).
**Resume: TODO 3e** (read-only connection: run the DELETE once without
`pytest.raises` to see the error type), then 3f, then Slice 0 wrap-up.

TODO 3e-3f done and reviewed (2026-11-07). Learned: `pytest.raises` (only
the failing line inside; `conn.close()` after the block), finding the
exception type from the traceback's last `E` line, `__mro__` and catching
specific vs broad types, `is None` vs `== None`, conditional expressions and
method chaining in `local_day`, flaky tests (an aware timestamp's day depends
on the machine's timezone; the user proved it by testing `+00:00`, which
gives `2026-11-04` on this machine).
Wrap-up done: full suite run; reader output differs from the `before-*.md`
baseline only because of a 2026-11-06 ~21:00 pipeline run (yesterday's
`after-*.md` matched exactly), so a before/after check needs frozen data;
bad `--since 2026-13-01` gives a clean argparse error. Scaffold `TODO (you)`
comments in the test file replaced with docstrings.
3f reverted to the naive string; full suite 47 passed. Slice 0 code
committed 2026-11-07.
**Resume (still Slice 0):** user writes `docs/learning/slice-00-queries.md`,
Claude checks it for accuracy. Then Slice 1 (FastAPI hello + briefing, A1).

Original plan:
1. Mode chosen: **Scaffold**. Claude sets up the module and leaves
   `# TODO (you):` gaps in the instructive parts (moving the load
   functions, the test fixture and assertions).
2. Create `src/aimobility_news/web/__init__.py` and `web/queries.py`
   (standard library only, read-only).
3. Move into it from `reader.py`: `connect_read_only`, `local_day`,
   `load_its_rows`, `load_episodes`, `story_urls`, `ai_score`, and the
   constants they use (`DEFAULT_DB`, `AIDB_SOURCE`).
   `render_*`, `*_entries`, argument parsing and `main()` stay in `reader.py`.
4. `reader.py` imports from `.web.queries`; the direct-path run form
   (`python src/.../reader.py`) is dropped (spec decision 5).
5. Check: `uv run python -m aimobility_news.reader` gives the same output as
   before (save a copy of the current output first to compare).
6. Tests: `tests/test_queries.py` with a temporary database, for
   `load_its_rows` (latest run wins) and `local_day`.

Learning log reviewed and revised 2026-11-24 (concepts sections: fixed the
fixture answer — each test gets its own fresh copy; expanded
connect_read_only, sqlite3.Row, pytest.raises). **Resume (still Slice 0):**
user writes the "Pitfalls I hit" and "How I'd explain it" sections of
`docs/learning/slice-00-queries.md`; then Slice 1.

Slice 1, part 1 done and reviewed (2026-11-24, Scaffold): `web/app.py`
(`GET /` → `home_page`, returns JSON) and `web/__main__.py`
(`uvicorn.run` on 127.0.0.1:8000) work; checked `/`, `/docs` and a 404.
Learned: routes and decorators, uvicorn as the server, `python -m` runs a
package's `__main__.py`, the `__name__ == "__main__"` guard, why the app is
not in `web/__init__.py`, parentheses vs commas for tuples. Uncommitted.
Optional break exercise not yet done (`@app.gett` → error at import time).
Tidy-up pending: replace the `TODO (you)` comment blocks, drop the extra
parentheses in `return`.
**Resume: Slice 1, part 2** — Jinja2 templates (`base.html` + inheritance),
then the briefing page at `/` (BR-1, BR-2, BR-3, BR-4, BR-8) with a base
stylesheet, using `load_its_rows` / `load_episodes` / `story_urls`. Then
run-and-break, recap, learning log `docs/learning/slice-01-fastapi.md`.

Slice 1 part 2 scaffold written 2026-11-24: `queries.py` gained
`latest_pipeline_run` and `load_run_items` (digest order as
`ranking.digest_order()`); `app.py` renders `briefing.html` (extends
`base.html`, includes `_item.html`) with a `local_time` filter and
`/static/style.css`. Renders with 200 OK; 54 tests pass. Part 1 tidied.
**Resume: user fills TODO 3 (`app.py`, split items), TODO 4
(`briefing.html`, Also notable section), TODO 5 (`_item.html`, summary
block, BR-4); then Claude reviews.** Part 3 after: AI Daily Brief section
(BR-5), run-and-break, learning log.

Slice 1 part 2 done and reviewed (2026-11-25, Scaffold): TODO 3 (split
items, a for loop with if/elif), TODO 4 ("Also notable" section in
`{% if notable %}`), TODO 5 (summary block, nested if/elif/else) filled by
the user; TODO comments cleaned up by Claude. Page renders 200 OK, 54 tests
pass. Uncommitted. Learned: `elif`, not `elseif` (SyntaxError when the file
loads); a stray `{% endblock %}` → TemplateSyntaxError "unknown tag", and
Jinja tracebacks point at the template file and line; `loop` is NOT passed
to `{% include %}` (`item` and `{% set %}` variables are), so
`{% set num = loop.index %}` hands the counter over (a Claude scaffold bug,
hidden while `qualified` was empty); a missing variable renders as "" with
no error (StrictUndefined would catch it: optional micro-exercise); Jinja
does not check HTML (`class=""summary"`, a missing `<`), so check with
View Source.
**Resume: Slice 1 part 3** — AI Daily Brief section (BR-5), then
run-and-break, recap, learning log `docs/learning/slice-01-fastapi.md`.
Slice 0 learning log "Pitfalls" / "Explain it" sections still pending.

Slice 1 part 3 scaffold written 2026-11-26 (Scaffold, uncommitted):
`queries.load_run_aidb` (all AIDB rows of a run, AI-headline order);
`app.aidb_items()` loads the run's episodes and indexes stories by URL;
`briefing.html` AI Daily Brief section incl. the empty state (latest run
2026-11-25 08:47 published no AI headlines, so today shows the empty state);
new `_aidb_item.html`; `<details>` CSS. Renders 200 OK, 54 tests pass.
Briefing covered: JSON column → dicts (`json.loads`, Jinja `.key`), joining
two sources with a dict keyed by URL (`.get()` vs `[]`), `<details>`/`<summary>`.
**Resume: user fills TODO 6 (`app.py`, the loop in `aidb_items`) — success =
"2 stories with their scores" on `/`; then TODO 7 (`_aidb_item.html`, key
points in `<details>`); Claude reviews.** Then run-and-break, recap,
learning log `docs/learning/slice-01-fastapi.md`.

Slice 1 part 3 TODO 6-7 done and reviewed (2026-12-02, Scaffold,
uncommitted). TODO 6 (`aidb_items` loop) re-explained: two halves joined by
URL (DB rows have scores, story sets have text), `by_url` index of
`(ep, story)` tuples, `.get()` + `continue`, `ep["items"]` vs `ep.items`
(dict method); also `set.add`/`seen` in `story_urls`, `a, b = [], set()`
unpacking vs `seen = [], set()` (a tuple), `{}` is a dict. TODO 7 (key
points in `<details>`) took several rounds. Learned: Jinja blocks close
innermost-first ("looking for 'endfor'"); a `for` has its own `{% else %}`;
only what is between `for`/`endfor` repeats (4 `<ul>` vs 24 `</ul>` when
`</ul>` sat inside the loop); `<details">` is an unknown element
`details"`; `<summary>` is the label, the content goes inside `<details>`;
checking pages from PowerShell (`Invoke-WebRequest -UseBasicParsing`,
TestClient script, `$env:PYTHONIOENCODING = "utf-8"`, tag counts). Page 200
with 4 AIDB headlines (latest run after the catch-up), 54 tests pass.
**Resume: Slice 1 wrap-up** — run-and-break (e.g. `@app.gett`), recap,
user writes `docs/learning/slice-01-fastapi.md`, commit if asked. Slice 0
log "Pitfalls" / "Explain it" sections still pending.

Slice 1 done (2026-12-02). Learning log `docs/learning/slice-01-fastapi.md`
reviewed over several rounds: concepts, HTML pieces and the request flow are
accurate (fixed: `block` is a slot base declares and a child overrides;
`by_url` is the lookup built before the join; `{{ }}` outputs, the dict
passes; a set is an unordered collection, not a list or a tuple). Optional
polish left to the user: "your" phrasing in Routes/Jinja, `by_url` contents
(URL → `(episode, story)`), "decorated" not "decorator" function, Pitfalls
as concrete happened → error → fix entries. Run-and-break step skipped
(`@app.gett` still available as an exercise).
**Resume: Slice 2 — detail pages (A2)**: path params, HTTPException,
`url_for`. Suggested mode: Scaffold. Slice 0 log "Pitfalls" / "Explain it"
sections still pending.

Slice 2 part 1 done and reviewed (2026-12-02, Scaffold, uncommitted):
`/article/{article_id}` (spec 5.3 sections 1-4 + text; classification
explanation and total formula are Slice 6, D2). Claude wrote
`load_latest_summary`, `load_latest_score`, `load_article_runs`,
`article.html`, table CSS. User wrote TODO 1 (`load_article`), TODO 2a
(route + `article_id: int`), TODO 2b (404 via HTTPException), TODO 3
(Details → link with `url_for` in `_item.html`). Learned: a REPL import is a
snapshot (restart after edits); `id` vs `article_id`; SQL `AND` is a logical
operator (`summary and content` = one boolean column; `row.keys()` caught
it); 422 (bad input, from the type hint) vs 404 (ours: no such row; or
FastAPI's "Not Found": no route) vs 500; without the 404 the page rendered
an empty "article" with 200 (Jinja: None.attr → ""), worse than a crash;
`raise` exits, `finally` still closes; guard clauses (the `else:` after
`raise` is optional, left in); `{# #}` hints are explanation, not code to
paste; `url_for` comes from Starlette's Jinja2Templates (`env.globals`,
`@pass_context` reads `request` from the context; route name = function
name; absolute URL). Optional: move `·` outside the Details link; try
`url_for('article_pag')` → NoMatchFound.
**Resume: Slice 2 part 2** — `/aidb/<date>` (AS-1) and
`/aidb/<date>/<story>` (AS-2; AS-3 story-set switch probably later), reusing
`aidb_items`/`story_urls`; then run-and-break (422/404/NoMatchFound), recap,
learning log `docs/learning/slice-02-detail-pages.md`, commit if asked.

Slice 2 part 2a done and reviewed (2026-12-03, Scaffold, committed):
`/aidb/{episode_date}` episode page (AS-1). Claude wrote `episode_stories()`
(story set joined to statuses by URL), `aidb_episode.html`, and
`episode_date` on the briefing's AIDB items. User wrote TODO 4
(`load_episode_rows`: latest pipeline row per story URL), TODO 5
(`episode_date: date` hint; 404 when no episode), TODO 6 ("All stories →"
link from `_aidb_item.html` with `url_for`). Learned: `ORDER BY ... DESC`
only sorts, the `seen` loop picks; without it a dict comprehension keeps
the LAST row = the oldest run (silent bug, hidden on clean dates like
12-01, shown on 11-04); clean test data can hide a bug; SQLite
`OperationalError: near "FROM"` = the mistake is just before (trailing
comma); Python needs commas between arguments, and a `SyntaxError` stops
the whole module from importing (every page down); `[]` is not `None`
(`if not episodes:` / `len(...) == 0`, then `episodes[0]`); an f-string in
the parameter tuple builds a value (safe), in the SQL text it builds SQL;
`url_for(context, name, /, **path_params)`: path params are keyword-only,
the keyword = the `{...}` name in the decorator's path (TypeError "3
positional arguments" when passed positionally); which route renders which
template, and includes vs separate pages. Observed: 2026-11-05 has 11
scored rows but the openai story set shows 9 stories: the other 2 belong
to the Ollama split (motivates AS-3).
Not done: run-and-break (`date=` in url_for → NoMatchFound; is
`/aidb/2026-12-1` accepted or 422?).
**Resume: Slice 2 part 2b** — AS-2 story page `/aidb/{episode_date}/{story_id}`
(two path params; headline, summary, key points, window, episode link at
that point, scoring panel with AI score emphasised and the AIDB headline
rule); link each story row on the episode page to it. AS-3 (story-set
switch) after or with it. Then recap, learning log
`docs/learning/slice-02-detail-pages.md`. Slice 0 log "Pitfalls" /
"Explain it" sections still pending.
