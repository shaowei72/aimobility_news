# Slice 0 — shared queries module

## What I built
- Moved the database queries out of reader.py into a shared module, web/queries.py, so the command-line reader and the web app can use the same read-only code.

## Concepts
### SQLite from Python
- What does connect_read_only() do differently from a normal connection?
  It does three things:
  1. It checks that the database file exists first and stops with a clear message if not. A normal sqlite3.connect() would silently create a new, empty database at a wrong path.
  2. It opens the file with the URI `file:...?mode=ro`, so SQLite itself enforces read-only: any write (INSERT, DELETE, ...) raises sqlite3.OperationalError.
  3. It sets `conn.row_factory = sqlite3.Row`, so rows come back as sqlite3.Row instead of plain tuples.
- What is sqlite3.Row, and how do I read a column from it?
  A single row of results returned from a database query is stored in sqlite3.Row. We access column values by column name (`row["title"]`) or by numerical index (`row[0]`). Asking for a column name that doesn't exist raises IndexError.
- Why ? placeholders instead of f-strings in SQL?
  To separate SQL statements from parameter values, thereby preventing SQL injection and handling parameter quoting and escaping automatically.

### Load vs render
- Why keep the query functions apart from the Markdown functions?
  One is for querying the database, while the other is for rendering. This allows the same query functions to be reused across different interfaces (today the CLI reader, next the web app), and allows each component to be developed, tested and maintained independently.

### Testing with pytest
- What is a fixture, and what does its_db give each test?
  A fixture in pytest is a reusable function that prepares the resources, data or environment needed by a test. A test gets a fixture just by naming it as a parameter (`def test_x(its_db):`).
  its_db gives each test its own fresh copy of a small database, built the same way each time in a new temporary folder (via temp_db and pytest's tmp_path), so one test can't change what another test sees. It returns the database path, not a connection.

- ERROR vs FAILED: what's the difference?
  FAILED: the test function ran but hit a failed assertion or an unexpected exception.
  ERROR: something went wrong during the test setup or teardown, e.g. a fixture raised an exception or the database was missing.

- How do I test that code raises an error (pytest.raises)?
  ```python
  with pytest.raises(ExpectedException):
      <code>
  ```
  This runs `<code>`, which is expected to raise that specific exception. The test fails if the block raises nothing or raises a different exception type. Put only the line that should fail inside the `with` block, and do cleanup such as `conn.close()` after it.

- How do I prove a test can actually fail?
  Deliberately introduce a fault into the code being tested, verify that the test fails for the expected reason, restore the correct code and verify that the test passes again. (I did this by flipping `ORDER BY d.run_id DESC` to `ASC`, and test 3b caught it.)

## Pitfalls I hit
- (TypeError, NameError, IndexError, OperationalError: what caused each?)
- (Tests that pass on an empty result; != vs not in; list vs set)
- (Timezones and flaky tests)

## How I'd explain it to someone else
- (A short paragraph, as if teaching a colleague)
