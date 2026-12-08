# InternTrack AI 🧑‍💻

A beginner-friendly web app for interns to log daily work and generate
AI-powered weekly progress reports using IBM watsonx.ai.

---

## Features

- **Daily log form** — record date, task, hours worked, and optional notes
- **Entries table** — view all logged work at a glance
- **Weekly report** — pick a date range and let AI generate a structured
  summary with sections: Summary, Tasks Completed, Total Hours, and Next Steps

---

## Prerequisites

- Python 3.9 or higher
- An [IBM Cloud](https://cloud.ibm.com) account
- A [watsonx.ai](https://www.ibm.com/products/watsonx-ai) project with at least
  one foundation model enabled

---

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd interntrack-ai
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure credentials

Create a file named `.env` in the project root (this file is listed in
`.gitignore` and will never be committed):

```
WATSONX_APIKEY=your-ibm-cloud-api-key
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_PROJECT_ID=your-watsonx-project-id
WATSONX_MODEL_ID=ibm/granite-13b-instruct-v2
```

| Variable | Where to find it |
|---|---|
| `WATSONX_APIKEY` | IBM Cloud → Manage → Access → API keys |
| `WATSONX_URL` | Depends on region — `us-south`, `eu-de`, `jp-tok`, etc. |
| `WATSONX_PROJECT_ID` | watsonx.ai → Your project → Manage → General |
| `WATSONX_MODEL_ID` | Any model ID listed in watsonx.ai Prompt Lab |

---

## Running the app

```bash
streamlit run app.py
```

The app opens automatically at `http://localhost:8501`.

---

## How to use

1. **Log your work** — Fill in today's date, what you worked on, how many
   hours, and any notes. Click **Save Entry**.
2. **View your history** — The entries table below the form updates immediately.
3. **Generate a weekly report** — In the left sidebar, select a start and end
   date covering the week you want to summarise, then click
   **✨ Generate Weekly Report**. The AI will produce a short professional
   summary in seconds.

---

## Project structure

```
interntrack-ai/
├── app.py            # Streamlit UI — the only file you run
├── db.py             # SQLite helpers (init, insert, query)
├── ai_report.py      # IBM watsonx.ai report generation
├── requirements.txt  # Python dependencies
├── README.md         # This file
├── interntrack.db    # Created automatically on first run (do not commit)
└── .env              # Your credentials (do not commit)
```

---

## Running tests

```bash
pytest
```

Test files live alongside the source files and are named `test_*.py`.

---

## Notes

- `interntrack.db` is created automatically the first time you run the app —
  you do not need to set up anything manually.
- The `.env` file and `interntrack.db` are both listed in `.gitignore` to
  prevent accidental commits.
- If a required environment variable is missing, the app will display a clear
  error message in the sidebar instead of crashing.
