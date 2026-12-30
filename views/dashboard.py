
"""TaskPilot — Modern Lavender Student Dashboard."""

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

    # Dashboard styling
    st.markdown(
        """
        <style>
        .dashboard-date {
            color: #8B7BA5;
            font-size: 12px;
            font-weight: 600;
            letter-spacing: 1px;
            text-transform: uppercase;
        }

        .welcome-title {
            color: #35264D;
            font-size: 32px;
            font-weight: 700;
            margin: 5px 0;
            font-family: 'Outfit', sans-serif;
        }

        .welcome-description {
            color: #766B87;
            font-size: 14px;
            line-height: 1.7;
        }

        .section-heading {
            color: #35264D;
            font-size: 17px;
            font-weight: 700;
            margin-bottom: 12px;
        }

        .deadline-card {
            background: #FBFAFE;
            border: 1px solid #EEE8F7;
            border-radius: 12px;
            padding: 13px;
            margin-bottom: 9px;
        }

        .deadline-title {
            color: #35264D;
            font-size: 14px;
            font-weight: 700;
        }

        .deadline-subtitle {
            color: #9388A3;
            font-size: 11px;
            margin-top: 5px;
        }

        .activity-item {
            border-left: 3px solid #B69CE0;
            padding: 5px 0 8px 12px;
            margin-bottom: 10px;
        }

        .activity-title {
            color: #49385F;
            font-weight: 600;
            font-size: 13px;
        }

        .activity-detail {
            color: #91869F;
            font-size: 12px;
            margin-top: 3px;
        }

        div[data-testid="stMetric"] {
            background: linear-gradient(145deg, #FFFFFF, #FBF9FF);
            border: 1px solid #EAE3F5;
            border-radius: 15px;
            padding: 17px 16px;
            box-shadow: 0 3px 12px rgba(100, 70, 140, 0.04);
        }

        div[data-testid="stMetricLabel"] {
            color: #837792;
            font-weight: 600;
        }

        div[data-testid="stMetricValue"] {
            color: #493365;
            font-weight: 700;
        }

        div[data-testid="stExpander"] {
            border: 1px solid #EAE3F5;
            border-radius: 14px;
            background: white;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # --------------------------------------------------
    # Welcome section
    # --------------------------------------------------

    st.markdown(
        f"""
        <div class="dashboard-date">
            {date.today().strftime("%A, %B %d, %Y")}
        </div>
        <div class="welcome-title">
            Welcome back, {html.escape(summary['user']['full_name'])}! ✨
        </div>
        <div class="welcome-description">
            Your personal academic workspace is ready.
            Let's make today productive, one task at a time!
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        hero_left, hero_right = st.columns(
            [3, 1],
            vertical_alignment="center",
        )

        with hero_left:
            st.markdown("### Your study journey starts here 💜")

            st.write(
                f"You have **{stats['pending_tasks']} active tasks** "
                f"and have studied **{stats['today_study_hours']} hours today**. "
                f"Your daily study goal is **{user['daily_goal_hours']} hours**."
            )

            progress = min(
                stats["today_study_hours"] / max(user["daily_goal_hours"], 1),
                1.0,
            )

            st.progress(progress)

            st.caption(
                f"{round(progress * 100)}% of your daily study goal completed"
            )

            b1, b2 = st.columns(2)

            with b1:
                if st.button(
                    "📅  Open AI Planner",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state["page"] = "AI Study Planner"
                    st.rerun()

            with b2:
                if st.button(
                    "📝  View My Tasks",
                    use_container_width=True,
                ):
                    st.session_state["page"] = "My Tasks"
                    st.rerun()

            if stats["total_tasks"] == 0:
                if st.button("🌱 Load sample CS tasks"):
                    db.seed_sample_data(user["id"])
                    st.success("Sample tasks and study logs added!")
                    st.rerun()

        with hero_right:
            mascot_path = ASSETS_DIR / "mascot_hero.jpg"
            if mascot_path.exists():
                st.image(str(mascot_path), use_container_width=True)

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    # --------------------------------------------------
    # Statistics cards
    # --------------------------------------------------

    st.markdown("### Your productivity overview")

    metrics = [
        ("📚 Total Tasks", stats["total_tasks"]),
        ("✅ Completed", stats["completed_tasks"]),
        ("⏳ Pending", stats["pending_tasks"]),
        ("⚠️ Overdue", stats["overdue_tasks"]),
        ("⏰ Today's Study", f"{stats['today_study_hours']}h"),
        ("🏆 Weekly Score", f"{stats['weekly_productivity_percent']}%"),
    ]

    for start in range(0, len(metrics), 3):
        cols = st.columns(3)
        for col, (label, value) in zip(cols, metrics[start:start + 3]):
            with col:
                st.metric(label, value)

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    # --------------------------------------------------
    # Charts
    # --------------------------------------------------

    st.markdown("### Your progress at a glance")

    chart_left, chart_right = st.columns([1.35, 1], gap="medium")

    with chart_left:
        with st.container(border=True):
            st.markdown("#### 📈 Weekly Study Hours")
            st.caption("Track your daily study consistency.")

            df_week = pd.DataFrame(summary["weekly_series"])

            if not df_week.empty:
                fig_week = px.bar(
                    df_week,
                    x="label",
                    y="hours",
                    color_discrete_sequence=["#A78BDB"],
                    labels={
                        "label": "Day",
                        "hours": "Study Hours",
                    },
                )

                fig_week.add_hline(
                    y=user["daily_goal_hours"],
                    line_dash="dash",
                    line_color="#D18BB8",
                    annotation_text="Daily goal",
                    annotation_position="top left",
                )

                fig_week.update_layout(
                    height=290,
                    margin=dict(l=10, r=10, t=25, b=10),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                    font=dict(color="#746783"),
                    showlegend=False,
                    xaxis=dict(showgrid=False),
                    yaxis=dict(
                        showgrid=True,
                        gridcolor="#F0ECF5",
                        rangemode="tozero",
                    ),
                )

                fig_week.update_traces(
                    marker_line_width=0,
                    marker_cornerradius=6,
                )

                st.plotly_chart(
                    fig_week,
                    use_container_width=True,
                )
            else:
                st.info("Your weekly study chart will appear here.")

    with chart_right:
        with st.container(border=True):
            st.markdown("#### 🍩 Task Distribution")
            st.caption("See how your tasks are progressing.")

            df_status = pd.DataFrame(
                [
                    item
                    for item in summary["status_breakdown"]
                    if item["value"] > 0
                ]
            )

            if df_status.empty:
                st.info("Add your first task to see your progress.")
            else:
                fig_pie = px.pie(
                    df_status,
                    names="name",
                    values="value",
                    hole=0.65,
                    color="name",
                    color_discrete_map={
                        "Completed": "#9675D5",
                        "In Progress": "#C2A9E8",
                        "Pending": "#E8DFF5",
                    },
                )

                fig_pie.update_layout(
                    height=290,
                    margin=dict(l=5, r=5, t=15, b=10),
                    paper_bgcolor="#FFFFFF",
                    font=dict(color="#746783"),
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=-0.12,
                        xanchor="center",
                        x=0.5,
                    ),
                )

                fig_pie.update_traces(
                    textposition="inside",
                    textinfo="percent",
                )

                st.plotly_chart(
                    fig_pie,
                    use_container_width=True,
                )

    # --------------------------------------------------
    # Upcoming deadlines and daily tip
    # --------------------------------------------------

    st.markdown("### Stay on top of your day")

    deadline_col, tip_col = st.columns(
        [1.3, 1],
        gap="medium",
    )

    with deadline_col:
        with st.container(border=True):
            st.markdown("#### 📌 Upcoming Deadlines")

            deadlines = summary["upcoming_deadlines"]

            if not deadlines:
                empty_path = ASSETS_DIR / "mascot_empty.jpg"

                if empty_path.exists():
                    st.image(str(empty_path), width=110)

                st.success("You're all caught up! No pending deadlines.")
            else:
                for task in deadlines:
                    is_overdue = (
                        task["due_date"] < summary["today_date"]
                    )

                    due_color = "#C44C72" if is_overdue else "#86749F"

                    st.markdown(
                        f"""
                        <div class="deadline-card">
                            <div class="deadline-title">
                                {html.escape(task['title'])}
                            </div>
                            <div class="deadline-subtitle">
                                {html.escape(task['subject'])}
                                &nbsp; · &nbsp;
                                {html.escape(task['priority'])}
                                &nbsp; · &nbsp;
                                {task['estimated_minutes']} min
                            </div>
                            <div style="
                                color:{due_color};
                                font-size:11px;
                                font-weight:600;
                                margin-top:7px;
                            ">
                                {'⚠️ Overdue · ' if is_overdue else '📅 Due · '}
                                {html.escape(task['due_date'])}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    if st.button(
                        "✓ Mark as completed",
                        key=f"dash_done_{task['id']}",
                        use_container_width=True,
                    ):
                        db.update_task(
                            user["id"],
                            task["id"],
                            status="Completed",
                        )
                        st.rerun()

    with tip_col:
        with st.container(border=True):
            tip = summary["daily_tip"]

            st.markdown("#### 💡 Daily Study Tip")
            st.caption(
                f"Today's focus · {tip.get('category', 'Study Habit')}"
            )

            st.markdown(
                f"""
                <div style="
                    background:#F7F2FD;
                    border-radius:13px;
                    padding:17px;
                    color:#58456F;
                    font-size:14px;
                    line-height:1.7;
                    min-height:115px;
                ">
                    ✨ {html.escape(tip['tip'])}
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

            if st.button(
                "🔄 Generate a new tip",
                key="refresh_tip_btn",
                use_container_width=True,
            ):
                try:
                    fresh = gemini_service.generate_daily_tip(
                        summary["subjects"],
                        stats["pending_tasks"],
                    )

                    db.save_daily_tip(
                        user["id"],
                        fresh.tip,
                        fresh.category,
                        True,
                    )

                    st.rerun()

                except Exception as exc:
                    st.error(str(exc))

            st.divider()

            st.markdown("#### 🕒 Recent Activity")

            if not summary["recent_activities"]:
                st.caption("Your recent actions will appear here.")
            else:
                for activity in summary["recent_activities"][:5]:
                    st.markdown(
                        f"""
                        <div class="activity-item">
                            <div class="activity-title">
                                {html.escape(str(activity['action']))}
                            </div>
                            <div class="activity-detail">
                                {html.escape(str(activity['detail']))}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    # --------------------------------------------------
    # Study session logger
    # --------------------------------------------------

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    with st.expander("📝  Log your study session", expanded=False):
        st.write(
            "Record your study time and keep track of your learning progress."
        )

        with st.form("dash_log_study"):
            lc1, lc2, lc3 = st.columns([1.5, 1, 1])

            subject = lc1.text_input(
                "Subject",
                value=(
                    summary["subjects"][0]
                    if summary["subjects"]
                    else "Machine Learning"
                ),
            )

            minutes = lc2.number_input(
                "Duration (minutes)",
                min_value=5,
                max_value=720,
                value=45,
                step=5,
            )

            log_date = lc3.date_input(
                "Study date",
                value=date.today(),
            )

            note = st.text_input(
                "Study note (optional)",
                placeholder="Example: Completed Chapter 3 exercises",
            )

            submitted = st.form_submit_button(
                "💜 Save Study Session",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                if not subject.strip():
                    st.error("Please enter a subject.")
                else:
                    db.add_study_log(
                        user["id"],
                        subject.strip(),
                        int(minutes),
                        log_date.isoformat(),
                        note.strip(),
                    )

                    st.success(
                        f"Successfully logged {int(minutes)} minutes of {subject}!"
                    )
                    st.rerun()
