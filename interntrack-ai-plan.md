# InternTrack AI — Project Plan

## Top-Level Overview

**Goal:** Build a beginner-friendly Streamlit web app called **InternTrack AI** where
interns log their daily work, and an AI model (served via IBM watsonx.ai) generates a
weekly progress report on demand.

**Scope:**
- Five files: `app.py`, `db.py`, `ai_report.py`, `requirements.txt`, `README.md`
- SQLite for local data storage (zero setup, file-based)
- `ibm-watsonx-ai` Python SDK for text generation
- Streamlit for the UI (single-page, no routing needed)
- Model ID and credentials read from environment variables (configurable, never hardcoded)

**Non-goals:**
- User authentication / multi-user support
- Deployment to cloud (local `streamlit run` only)
- Automated scheduling of report generation (button-triggered only)

---

## Sub-Tasks

---

### Sub-Task 1 — Create `requirements.txt`

**Status:** [x] done

**Intent:**
Define all Python dependencies so any developer can recreate the environment with one
command (`pip install -r requirements.txt`). This is the foundation everything else builds on.

**Expected Outcomes:**
- A `requirements.txt` file exists at the project root.
- Running `pip install -r requirements.txt` installs Streamlit, the watsonx.ai SDK,
  and any other needed packages without errors.

**Todo List:**
1. Add `streamlit` as a dependency.
2. Add `ibm-watsonx-ai` as a dependency.
3. Add `python-dotenv` as a dependency (for loading `.env` files with credentials).

**Relevant Context:**
- The IBM watsonx.ai SDK package name on PyPI is `ibm-watsonx-ai`.
- `python-dotenv` lets beginners store secrets in a `.env` file without touching shell config.

---

### Sub-Task 2 — Create `db.py`

**Status:** [x] done

**Intent:**
Isolate all database logic in one file. The rest of the app imports simple functions from
here and never writes raw SQL. This keeps `app.py` clean and readable for beginners.

**Expected Outcomes:**
- `db.py` exists and can be imported without errors.
- It exposes four functions:
  - `init_db()` — creates the SQLite database file and the `entries` table if it doesn't exist.
  - `add_entry(date, task, hours, notes)` — inserts one daily work entry.
  - `get_all_entries()` — returns every row in the table, newest first.
  - `get_entries_between(start_date, end_date)` — returns rows where date falls in range.
- The SQLite file is named `interntrack.db` and stored in the project root.
- Each function uses simple `try/except` to catch `sqlite3.Error` and print a readable
  message rather than crashing with a raw traceback.

**Todo List:**
1. Import `sqlite3` from the standard library.
2. Define a constant `DB_PATH = "interntrack.db"`.
3. Write `init_db()`: open a connection with `sqlite3.connect(DB_PATH)`, execute
   `CREATE TABLE IF NOT EXISTS entries` with columns:
   - `id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `date` TEXT NOT NULL  (store as `YYYY-MM-DD`)
   - `task` TEXT NOT NULL
   - `hours` REAL NOT NULL
   - `notes` TEXT
   Commit, close, wrap in `try/except sqlite3.Error`.
4. Write `add_entry(date, task, hours, notes)`: connect, `INSERT INTO entries`, commit,
   close. Wrap in `try/except sqlite3.Error`.
5. Write `get_all_entries()`: connect, `SELECT * FROM entries ORDER BY date DESC`,
   use `conn.row_factory = sqlite3.Row` so callers get dict-like rows, return list.
   Wrap in `try/except sqlite3.Error`, return `[]` on error.
6. Write `get_entries_between(start_date, end_date)`: same as above but add
   `WHERE date BETWEEN ? AND ?` with `(start_date, end_date)` as parameters.
   Return `[]` on error.

**Relevant Context:**
- Use Python's built-in `sqlite3` — no extra install needed.
- Store dates as ISO-format text strings (`YYYY-MM-DD`) for easy sorting and filtering.
- `get_entries_between` will feed directly into the prompt sent to watsonx.ai.
- `conn.row_factory = sqlite3.Row` lets callers access columns by name
  (e.g. `row["task"]`) — beginner-friendly and avoids index-based access.
- `hours` is `REAL` (float) so interns can log half-hours (e.g. `1.5`).

---

### Sub-Task 3 — Create `ai_report.py`

**Status:** [x] done

**Intent:**
Isolate all IBM watsonx.ai logic in one file. It reads credentials from environment
variables, builds a prompt from the week's logs, calls the model, and returns the
generated report text. Nothing in this file is UI-specific.

**Expected Outcomes:**
- `ai_report.py` exists and can be imported without errors.
- It exposes one function: `generate_report(logs: list) -> str`.
- Credentials and model ID are read from these environment variables:
  - `WATSONX_API_KEY` — IBM Cloud API key
  - `WATSONX_URL` — watsonx.ai service URL (e.g. `https://us-south.ml.cloud.ibm.com`)
  - `WATSONX_PROJECT_ID` — watsonx.ai project ID
  - `WATSONX_MODEL_ID` — model identifier (e.g. `ibm/granite-13b-instruct-v2`)
- The function returns a plain string containing the AI-generated report.

**Todo List:**
1. Import `os` and `ModelInference` from `ibm_watsonx_ai.foundation_models`.
2. Read the four environment variables at the top of the function (or at module level).
3. Build a text prompt from the `logs` list — format each log as
   `"- {date}: {description}"` and prepend a system instruction asking for a
   weekly progress summary.
4. Instantiate `ModelInference` with `model_id`, `credentials` dict
   (`apikey`, `url`), and `project_id`.
5. Call `model.generate_text(prompt=...)` and return the result string.
6. If any required environment variable is missing, return a clear error string
   instead of crashing (friendly for beginners).

**Relevant Context:**
- SDK usage pattern from IBM docs:
  ```
  from ibm_watsonx_ai.foundation_models import ModelInference
  model = ModelInference(
      model_id="<model-id>",
      credentials={"apikey": "<key>", "url": "<url>"},
      project_id="<project-id>"
  )
  result = model.generate_text(prompt="...")
  ```
- Environment variables are loaded by `python-dotenv` in `app.py` before this module
  is called.

---

### Sub-Task 4 — Create `app.py`

**Status:** [x] done

**Intent:**
Wire the UI together. `app.py` is the only file a user runs (`streamlit run app.py`).
It calls `db.py` for data and `ai_report.py` for AI, but contains no SQL or SDK code
itself. Keep the layout simple: one page with a log form at the top and report output
at the bottom.

**Expected Outcomes:**
- Running `streamlit run app.py` opens a working web app in the browser.
- Users can fill in a date and a description and click **"Log Today's Work"** to save
  an entry.
- Users can pick a date range (defaulting to the current week) and click
  **"Generate Weekly Report"** to see the AI-generated summary.
- Past logs for the selected week are displayed in a table above the report.

**Todo List:**
1. At the very top, call `load_dotenv()` from `python-dotenv` to load `.env` credentials.
2. Call `db.init_db()` on startup to ensure the database table exists.
3. Build the **Log Entry** section:
   - `st.date_input` for the date (default: today).
   - `st.text_area` for the work description.
   - A **"Log Today's Work"** button that calls `db.add_log()` and shows a success message.
4. Add a visual divider (`st.divider()`).
5. Build the **Weekly Report** section:
   - Two `st.date_input` fields for start and end of the week.
   - Call `db.get_logs_for_week()` and display the results with `st.dataframe()`.
   - A **"Generate Weekly Report"** button that calls `ai_report.generate_report()`
     with the fetched logs and displays the result with `st.write()`.
6. Add a page title with `st.title("InternTrack AI 🧑‍💻")`.

**Relevant Context:**
- `app.py` orchestrates `db.py` and `ai_report.py` — it imports both modules.
- Keep each UI section under its own `st.header()` for clarity.
- Use `st.spinner("Generating report...")` while the AI call is in progress.

---

### Sub-Task 5 — Create `README.md`

**Status:** [ ] pending

**Intent:**
Give any beginner the exact steps to get the app running from scratch — from cloning
the repo to seeing the UI in their browser.

**Expected Outcomes:**
- `README.md` exists with clear, numbered setup instructions.
- A reader with no prior context can follow it and run the app successfully.

**Todo List:**
1. Write a short project description (1–2 sentences).
2. List prerequisites: Python 3.9+, an IBM Cloud account, a watsonx.ai project.
3. Document how to install dependencies: `pip install -r requirements.txt`.
4. Document how to create a `.env` file with the four required variables:
   `WATSONX_API_KEY`, `WATSONX_URL`, `WATSONX_PROJECT_ID`, `WATSONX_MODEL_ID`.
5. Show the single command to run the app: `streamlit run app.py`.
6. Add a brief "How to use" section: log entries daily, then generate a report
   at the end of the week.
7. Add a note about where the SQLite database file is stored (`interntrack.db`).

**Relevant Context:**
- Credentials must never be committed to version control — mention adding `.env` to
  `.gitignore`.
- The watsonx.ai service URL and project ID are found in the IBM Cloud / watsonx.ai
  console.

---

## File Structure (Final)

```
interntrack-ai/
├── app.py            # Streamlit UI — the entry point
├── db.py             # SQLite helpers (init, insert, query)
├── ai_report.py      # watsonx.ai report generation
├── requirements.txt  # Python dependencies
├── README.md         # Setup and usage guide
├── interntrack.db    # Created automatically at first run (do not commit)
└── .env              # Credentials — never commit this file
```

## Data Flow

```
User fills form → app.py → db.add_log() → interntrack.db
User clicks report → app.py → db.get_logs_for_week() → ai_report.generate_report()
                                                          → ModelInference (watsonx.ai)
                                                          → report text → st.write()
```
