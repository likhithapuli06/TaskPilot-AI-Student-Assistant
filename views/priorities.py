"""Smart Priorities view with deadline ranking and Gemini AI prioritization."""

from datetime import date
import html
from pathlib import Path
import streamlit as st

from core import db, gemini_service

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_priorities(user: dict) -> None:
    st.markdown("## Smart Priorities")
    st.caption("Rank pending assignments and exams by deadline urgency, impact, and study effort.")

    open_tasks = [t for t in db.list_tasks(user["id"], sort_by="Deadline soonest") if t["status"] != "Completed"]
    if not open_tasks:
        with st.container(border=True):
            st.image(str(ASSETS_DIR / "mascot_empty.jpg"), width=150)
            st.markdown("### No pending tasks to prioritize")
            st.caption("Add your upcoming assignments, labs, or exams in My Tasks.")
        return

    b1, b2, _ = st.columns([1.2, 1.2, 2])
    if b1.button("Analyze with AI", type="primary", use_container_width=True):
        with st.spinner("Analyzing task urgency with Gemini..."):
            try:
                report = gemini_service.analyze_smart_priorities(date.today().isoformat(), open_tasks)
                st.session_state["priority_report"] = report.model_dump()
                st.success("Generated AI priority ranking.")
            except Exception as exc:
                st.error(str(exc))

    report = st.session_state.get("priority_report")
    if report and b2.button("Apply AI priorities", use_container_width=True):
        updated = 0
        valid_ids = {t["id"] for t in open_tasks}
        for rec in report["recommendations"]:
            if rec["task_id"] in valid_ids:
                db.update_task(user["id"], rec["task_id"], priority=rec["recommended_priority"])
                updated += 1
        st.success(f"Updated priorities on {updated} tasks.")
        st.rerun()

    if report:
        with st.container(border=True):
            st.markdown("**AI Priority Summary**")
            st.write(report["summary"])
            st.caption(f"**Recommended sequencing:** {report['focus_order_note']}")

    task_map = {t["id"]: t for t in open_tasks}
    items = (
        [(task_map[r["task_id"]], r) for r in sorted(report["recommendations"], key=lambda x: x["urgency_rank"]) if r["task_id"] in task_map]
        if report
        else [(t, None) for t in open_tasks]
    )

    today_str = date.today().isoformat()
    for idx, (task, rec) in enumerate(items, start=1):
        with st.container(border=True):
            c1, c2 = st.columns([3.5, 1.2], vertical_alignment="center")
            rank = rec["urgency_rank"] if rec else idx
            is_over = task["due_date"] < today_str
            c1.markdown(
                f"**{rank:02d}. {html.escape(task['title'])}**  \n"
                f"<span style='color:#6A647D;font-size:12px'>{html.escape(task['subject'])} · {html.escape(task['category'])} · "
                f"{'Overdue ' if is_over else 'Due '}{html.escape(task['due_date'])} · {task['estimated_minutes']}m</span>",
                unsafe_allow_html=True,
            )
            if rec:
                c1.markdown(f"**Why now:** {rec['reason']}  \n**First step:** {rec['suggested_next_step']}")
            prio_lbl = rec["recommended_priority"] if rec else task["priority"]
            c2.markdown(f"**Priority:** {prio_lbl}")
            if c2.button("Mark done", key=f"sp_done_{task['id']}", use_container_width=True):
                db.update_task(user["id"], task["id"], status="Completed")
                st.rerun()
