"""Progress Tracker view matching the TaskPilot reference layout."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core import db


def render_progress_tracker(user: dict) -> None:
    summary = db.get_dashboard_summary(user["id"])
    stats = summary["stats"]

    st.markdown("## Progress Tracker")
    st.caption("Visual breakdown of your completed workload, study trends, and subject momentum.")

    # 4 KPI Cards Row
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        with st.container(border=True):
            st.caption("Completion Rate")
            st.markdown(
                f"<div style='font-family:Outfit,sans-serif;font-size:36px;font-weight:700;color:#6D28D9;line-height:1.1;'>{stats['completion_rate']}%</div>",
                unsafe_allow_html=True,
            )
            st.progress(min(100, stats["completion_rate"]) / 100)
    with k2:
        with st.container(border=True):
            st.caption("Completed Tasks")
            st.markdown(
                f"<div style='font-family:Outfit,sans-serif;font-size:36px;font-weight:700;color:#0F7A4D;line-height:1.1;'>{stats['completed_tasks']}</div>",
                unsafe_allow_html=True,
            )
            st.caption(f"of {stats['total_tasks']} total tasks")
    with k3:
        with st.container(border=True):
            st.caption("Study Time Logged")
            st.markdown(
                f"<div style='font-family:Outfit,sans-serif;font-size:36px;font-weight:700;color:#171324;line-height:1.1;'>{stats['today_study_hours']:.1f}h</div>",
                unsafe_allow_html=True,
            )
            rem = f"{stats['remaining_goal_minutes']}m remaining" if stats["remaining_goal_minutes"] > 0 else "Daily goal met"
            st.caption(rem)
    with k4:
        with st.container(border=True):
            st.caption("Overdue Items")
            ov_color = "#B91C47" if stats["overdue_tasks"] > 0 else "#0F7A4D"
            st.markdown(
                f"<div style='font-family:Outfit,sans-serif;font-size:36px;font-weight:700;color:{ov_color};line-height:1.1;'>{stats['overdue_tasks']}</div>",
                unsafe_allow_html=True,
            )
            st.caption(f"Today's goal: {stats['goal_progress_percent']}% of {user['daily_goal_hours']}h")

    # 2-Column Charts Row
    c1, c2 = st.columns([1.35, 1], gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown("#### Daily Focus Minutes (Last 7 Days)")
            st.caption("Estimated effort completed each day")
            df_week = pd.DataFrame(summary["weekly_series"])
            fig_focus = px.bar(
                df_week,
                x="label",
                y="minutes",
                color_discrete_sequence=["#6D28D9"],
                labels={"label": "", "minutes": "Minutes"},
            )
            if df_week["minutes"].max() <= 4:
                fig_focus.update_yaxes(range=[0, 4], dtick=1)
            fig_focus.update_layout(
                height=300,
                margin=dict(l=10, r=10, t=12, b=10),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                yaxis=dict(gridcolor="#EAE6F2", griddash="dash"),
            )
            st.plotly_chart(fig_focus, use_container_width=True)

    with c2:
        with st.container(border=True):
            st.markdown("#### Progress by Category")
            st.caption("Completed versus pending tasks per area")
            df_cat = pd.DataFrame(summary["category_breakdown"])
            df_melt = df_cat.melt(id_vars=["category"], value_vars=["completed", "pending"], var_name="Status", value_name="Count")
            fig_cat = px.bar(
                df_melt,
                x="Count",
                y="category",
                color="Status",
                orientation="h",
                barmode="stack",
                color_discrete_map={"completed": "#6D28D9", "pending": "#E6DDF5"},
                labels={"category": "", "Count": "Tasks"},
            )
            fig_cat.update_layout(
                height=300,
                margin=dict(l=10, r=10, t=12, b=10),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                xaxis=dict(gridcolor="#EAE6F2", griddash="dash", dtick=1),
                showlegend=False,
            )
            st.plotly_chart(fig_cat, use_container_width=True)

    # Subject Momentum
    if summary["subject_breakdown"]:
        with st.container(border=True):
            st.markdown("#### Subject Momentum")
            for item in summary["subject_breakdown"]:
                pct = round((item["completed"] / item["total"]) * 100) if item["total"] > 0 else 0
                sc1, sc2, sc3 = st.columns([2, 3, 0.7], vertical_alignment="center")
                sc1.markdown(f"**{item['subject']}**  \n<span style='color:#6A647D;font-size:12px'>{item['completed']} of {item['total']} done · {item['study_hours']}h logged</span>", unsafe_allow_html=True)
                sc2.progress(pct / 100)
                sc3.markdown(f"**{pct}%**")
