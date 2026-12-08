"""
app.py — InternTrack AI
Run with:  streamlit run app.py
"""

import datetime

import streamlit as st
from dotenv import load_dotenv

import db

# ── Bootstrap ────────────────────────────────────────────────────────────────
load_dotenv()       # load .env credentials before anything else
db.init_db()        # create interntrack.db + entries table if not present

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(page_title="InternTrack AI", page_icon="🧑‍💻", layout="wide")
st.title("🧑‍💻 InternTrack AI")
st.caption("Log your daily internship work and generate AI-powered weekly reports.")

# ═════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Log an Entry
# ═════════════════════════════════════════════════════════════════════════════
st.header("📝 Log Today's Work")

with st.form("entry_form", clear_on_submit=True):
    col1, col2 = st.columns([1, 2])

    with col1:
        entry_date = st.date_input("Date", value=datetime.date.today())
        hours = st.number_input(
            "Hours worked", min_value=0.5, max_value=24.0, value=1.0, step=0.5
        )

    with col2:
        task = st.text_input("Task / What did you work on?", placeholder="e.g. Fixed login bug")
        notes = st.text_area("Notes (optional)", placeholder="Any extra detail…", height=100)

    submitted = st.form_submit_button("💾 Save Entry", use_container_width=True)

    # NOTE: validation and db.add_entry() are inside the form block so that
    # Streamlit captures the widget values *before* clear_on_submit resets them.
    if submitted:
        if not task.strip():
            st.warning("Please enter a task description before saving.")
        else:
            ok = db.add_entry(
                date=entry_date.isoformat(),
                task=task.strip(),
                hours=hours,
                notes=notes.strip(),
            )
            if ok:
                st.success(f"✅ Entry saved for {entry_date.strftime('%A, %d %b %Y')}!")
            else:
                st.error("❌ Could not save the entry. Check the terminal for details.")

# ═════════════════════════════════════════════════════════════════════════════
# SECTION 2 — All Entries Table
# ═════════════════════════════════════════════════════════════════════════════
st.divider()
st.header("📋 All Entries")

entries = db.get_all_entries()
if entries:
    st.dataframe(
        entries,
        use_container_width=True,
        column_order=["date", "task", "hours", "notes", "id"],
        column_config={
            "id":    st.column_config.NumberColumn("ID",    width="small"),
            "date":  st.column_config.TextColumn("Date",   width="small"),
            "task":  st.column_config.TextColumn("Task",   width="large"),
            "hours": st.column_config.NumberColumn("Hours", format="%.1f", width="small"),
            "notes": st.column_config.TextColumn("Notes",  width="medium"),
        },
        hide_index=True,
    )

    # ── Delete an entry ───────────────────────────────────────────────────────
    with st.expander("🗑️ Delete an entry"):
        valid_ids = [e["id"] for e in entries]
        delete_id = st.selectbox(
            "Select entry ID to delete",
            options=valid_ids,
            format_func=lambda eid: next(
                f"{eid} — {e['date']} · {e['task']}" for e in entries if e["id"] == eid
            ),
        )

        # Show details of the selected row so the user knows what they're deleting
        selected = next((e for e in entries if e["id"] == delete_id), None)
        if selected:
            st.caption(
                f"**{selected['date']}** · {selected['task']} "
                f"({selected['hours']:.1f} hrs)"
                + (f" — {selected['notes']}" if selected["notes"] else "")
            )

        # Two-click confirmation via session_state
        if "confirm_delete_id" not in st.session_state:
            st.session_state.confirm_delete_id = None

        if st.button("Delete entry", type="secondary"):
            st.session_state.confirm_delete_id = delete_id

        if st.session_state.confirm_delete_id == delete_id and delete_id is not None:
            st.warning(
                f"Are you sure you want to permanently delete entry **{delete_id}**? "
                "This cannot be undone."
            )
            col_yes, col_no = st.columns(2)
            with col_yes:
                if st.button("✅ Yes, delete it", type="primary"):
                    ok = db.delete_entry(delete_id)
                    st.session_state.confirm_delete_id = None
                    if ok:
                        st.success(f"Entry {delete_id} deleted.")
                        st.rerun()
                    else:
                        st.error("Could not delete the entry. Check the terminal for details.")
            with col_no:
                if st.button("❌ Cancel"):
                    st.session_state.confirm_delete_id = None
                    st.rerun()
else:
    st.info("No entries yet. Use the form above to log your first day!")

# ═════════════════════════════════════════════════════════════════════════════
# SIDEBAR — Weekly Report
# ═════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.header("📊 Weekly Report")
    st.caption("Pick a date range, then generate an AI summary.")

    today = datetime.date.today()
    # Default: Monday → today of the current week
    week_start_default = today - datetime.timedelta(days=today.weekday())

    start_date = st.date_input("Week start", value=week_start_default, key="sidebar_start")
    end_date   = st.date_input("Week end",   value=today,              key="sidebar_end")

    if start_date > end_date:
        st.warning("⚠️ Start date must be before end date.")
    else:
        week_entries = db.get_entries_between(
            start_date.isoformat(), end_date.isoformat()
        )
        count = len(week_entries)
        label = "1 entry" if count == 1 else f"{count} entries"
        st.markdown(f"**{label}** in selected range.")

        generate = st.button("✨ Generate Weekly Report", use_container_width=True)

        if generate:
            if not week_entries:
                st.warning("No entries found for the selected week. Log some work first!")
            else:
                try:
                    import ai_report
                    with st.spinner("Generating report…"):
                        report = ai_report.generate_report(week_entries)
                    st.subheader("AI Report")
                    st.write(report)
                except ImportError:
                    st.error(
                        "ai_report.py is not available yet. "
                        "Create it to enable AI report generation."
                    )
