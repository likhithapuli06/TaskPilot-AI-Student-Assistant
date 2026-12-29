"""Module A: Personalized Dashboard view with real SQLite metrics and Plotly charts."""

from datetime import date
import html
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from core import db, gemini_service

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_dashboard(user: dict) -> None:
    summary = db.get_dashboard_summary(user["id"])
    stats = summary["stats"]

    # Welcome banner
    with st.container(border=True):
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        with c1:
            st.caption(date.today().strftime("%A, %B %d, %Y"))
            st.markdown(f"## Welcome back, {summary['user']['full_name']}")
            st.write(
                f"Plan Smart. Study Better. Achieve More. You have **{stats['pending_tasks']} active tasks** "
                f"and **{stats['today_study_hours']}h** logged today toward your {user['daily_goal_hours']}h goal."
            )
            btn_cols = st.columns([1.2, 1.2, 1.4])
            with btn_cols[0]:
                if st.button("Open AI Planner", type="primary", use_container_width=True):
                    st.session_state["page"] = "AI Study Planner"
                    st.rerun()
            with btn_cols[1]:
                if st.button("Go to My Tasks", use_container_width=True):
                    st.session_state["page"] = "My Tasks"
                    st.rerun()
            with btn_cols[2]:
                if stats["total_tasks"] == 0:
                    if st.button("Load sample CS tasks", use_container_width=True):
                        db.seed_sample_data(user["id"])
                        st.success("Loaded 8 sample B.Tech CS tasks and 7-day study logs.")
                        st.rerun()
        with c2:
            st.image(str(ASSETS_DIR / "mascot_hero.jpg"), use_container_width=True)

    # KPI Row
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Total Tasks", stats["total_tasks"])
    k2.metric("Completed", stats["completed_tasks"])
    k3.metric("Pending", stats["pending_tasks"])
    k4.metric("Overdue", stats["overdue_tasks"])
    k5.metric("Today's Study", f"{stats['today_study_hours']}h")
    k6.metric("Weekly Score", f"{stats['weekly_productivity_percent']}%")

    # Charts Row
    ch1, ch2 = st.columns([1.4, 1], gap="medium")
    with ch1:
        with st.container(border=True):
            st.markdown("#### Weekly Study Hours")
            df_week = pd.DataFrame(summary["weekly_series"])
            fig_week = px.bar(
                df_week,
                x="label",
                y="hours",
                color_discrete_sequence=["#6D28D9"],
                labels={"label": "", "hours": "Hours"},
            )
            fig_week.add_hline(y=user["daily_goal_hours"], line_dash="dash", line_color="#B89EDB", annotation_text="Goal")
            fig_week.update_layout(height=270, margin=dict(l=10, r=10, t=20, b=10), plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF")
            st.plotly_chart(fig_week, use_container_width=True)

    with ch2:
        with st.container(border=True):
            st.markdown("#### Task Status Overview")
            df_status = pd.DataFrame([s for s in summary["status_breakdown"] if s["value"] > 0])
            if df_status.empty:
                st.info("No tasks yet. Add your first assignment to see the chart.")
            else:
                fig_pie = px.pie(
                    df_status,
                    names="name",
                    values="value",
                    hole=0.58,
                    color="name",
                    color_discrete_map={"Completed": "#6D28D9", "In Progress": "#B69CE0", "Pending": "#E6DDF5"},
                )
                fig_pie.update_layout(height=270, margin=dict(l=10, r=10, t=20, b=10))
                st.plotly_chart(fig_pie, use_container_width=True)

    # Deadlines + Daily Study Tip & Activity
    left_col, right_col = st.columns([1.35, 1], gap="medium")
    with left_col:
        with st.container(border=True):
            st.markdown("#### Upcoming Deadlines")
            deadlines = summary["upcoming_deadlines"]
            if not deadlines:
                st.image(str(ASSETS_DIR / "mascot_empty.jpg"), width=120)
                st.caption("All caught up — no pending deadlines.")
            else:
                for task in deadlines:
                    tc1, tc2, tc3 = st.columns([3.2, 1.4, 0.9], vertical_alignment="center")
                    tc1.markdown(
                        f"**{html.escape(task['title'])}**  \n"
                        f"<span style='color:#6A647D;font-size:12px'>{html.escape(task['subject'])} · {html.escape(task['priority'])} · {task['estimated_minutes']}m</span>",
                        unsafe_allow_html=True,
                    )
                    is_over = task["due_date"] < summary["today_date"]
                    tc2.markdown(
                        f"<span style='color:{'#B91C47' if is_over else '#5A546E'};font-size:12px;font-weight:600'>"
                        f"{'Overdue · ' if is_over else ''}{task['due_date']}</span>",
                        unsafe_allow_html=True,
                    )
                    if tc3.button("Done", key=f"dash_done_{task['id']}", use_container_width=True):
                        db.update_task(user["id"], task["id"], status="Completed")
                        st.rerun()
                    st.divider()

    with right_col:
        with st.container(border=True):
            tip = summary["daily_tip"]
            st.markdown(f"**Daily Study Tip · {tip.get('category', 'Study Habit')}**")
            st.write(tip["tip"])
            if st.button("Refresh tip with Gemini", key="refresh_tip_btn"):
                try:
                    fresh = gemini_service.generate_daily_tip(summary["subjects"], stats["pending_tasks"])
                    db.save_daily_tip(user["id"], fresh.tip, fresh.category, True)
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        with st.container(border=True):
            st.markdown("#### Recent Activity")
            if not summary["recent_activities"]:
                st.caption("Your recent actions will appear here.")
            else:
                for act in summary["recent_activities"][:5]:
                    st.markdown(f"**{act['action']}** — {act['detail']}")

    # Quick Study Session Logger
    with st.expander("Log a study session"):
        with st.form("dash_log_study"):
            lc1, lc2, lc3 = st.columns([1.5, 1, 1])
            subj = lc1.text_input("Subject", value=(summary["subjects"][0] if summary["subjects"] else "Machine Learning"))
            mins = lc2.number_input("Minutes", min_value=5, max_value=720, value=45, step=5)
            log_dt = lc3.date_input("Date", value=date.today())
            note = st.text_input("Note (optional)", placeholder="Chapter 3 practice problems")
            if st.form_submit_button("Save study session", type="primary"):
                db.add_study_log(user["id"], subj, int(mins), log_dt.isoformat(), note)
                st.success(f"Logged {int(mins)} minutes of {subj}.")
                st.rerun()
