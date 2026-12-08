"""
ai_report.py — AI report generation for InternTrack AI

Calls an IBM watsonx.ai foundation model to produce a structured weekly
progress report from a list of work entries.

Required environment variables (set in .env or your shell):
    WATSONX_APIKEY       — IBM Cloud API key
    WATSONX_URL          — watsonx.ai service URL
                           e.g. https://us-south.ml.cloud.ibm.com
    WATSONX_PROJECT_ID   — watsonx.ai project ID
    WATSONX_MODEL_ID     — model identifier
                           e.g. ibm/granite-13b-instruct-v2
"""

import os

from ibm_watsonx_ai.foundation_models import ModelInference


# ── Required environment variable names ──────────────────────────────────────
_REQUIRED_ENV_VARS = [
    "WATSONX_APIKEY",
    "WATSONX_URL",
    "WATSONX_PROJECT_ID",
    "WATSONX_MODEL_ID",
]


def _build_prompt(entries: list) -> str:
    """Format the entries into a structured prompt for the model."""
    lines = []
    for e in entries:
        line = f"- {e['date']}: {e['task']} ({e['hours']} hrs)"
        if e.get("notes"):
            line += f" — {e['notes']}"
        lines.append(line)

    entries_text = "\n".join(lines)
    total_hours = sum(e["hours"] for e in entries)

    prompt = f"""You are a professional career coach writing a concise weekly internship progress report.

Below are the work entries logged by an intern this week:

{entries_text}

Total hours logged: {total_hours:.1f}

Write a short, professional weekly progress report with exactly these four sections:

**Summary**
A 2-3 sentence overview of the week's work.

**Tasks Completed**
A bullet list of the tasks accomplished.

**Total Hours**
State the total hours worked this week.

**Next Steps**
Suggest 2-3 actionable next steps or areas to focus on next week.

Keep the tone professional but encouraging. Do not add any extra sections.
"""
    return prompt


def generate_report(entries: list) -> str:
    """
    Generate a weekly progress report using IBM watsonx.ai.

    Args:
        entries: List of dicts, each with keys: date, task, hours, notes.
                 Typically the output of db.get_entries_between().

    Returns:
        A formatted string containing the AI-generated report,
        or a human-readable error message if something goes wrong.
    """
    # ── Validate environment variables ───────────────────────────────────────
    missing = [v for v in _REQUIRED_ENV_VARS if not os.environ.get(v)]
    if missing:
        return (
            "⚠️ Cannot generate report — the following environment variables are not set:\n"
            + "\n".join(f"  • {v}" for v in missing)
            + "\n\nAdd them to your .env file and restart the app."
        )

    if not entries:
        return "⚠️ No entries were provided. Please select a date range that contains logged work."

    # ── Read credentials from environment ────────────────────────────────────
    api_key    = os.environ["WATSONX_APIKEY"]
    url        = os.environ["WATSONX_URL"]
    project_id = os.environ["WATSONX_PROJECT_ID"]
    model_id   = os.environ["WATSONX_MODEL_ID"]

    # ── Call the model ────────────────────────────────────────────────────────
    try:
        model = ModelInference(
            model_id=model_id,
            credentials={"apikey": api_key, "url": url},
            project_id=project_id,
        )
        prompt = _build_prompt(entries)
        report = model.generate_text(prompt=prompt)
        return report.strip()

    except Exception as e:
        return (
            f"❌ Failed to generate report.\n\n"
            f"Error: {e}\n\n"
            "Check that your WATSONX_APIKEY, WATSONX_URL, WATSONX_PROJECT_ID, "
            "and WATSONX_MODEL_ID are correct."
        )
