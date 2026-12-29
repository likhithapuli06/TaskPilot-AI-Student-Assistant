"""Settings view for profile editing, sample B.Tech CS data loading, and sign out."""

import streamlit as st

from core import db


def render_settings(user: dict) -> None:
    st.markdown("## Settings")
    st.caption("Manage your student profile, daily study targets, and workspace data.")

    summary = db.get_dashboard_summary(user["id"])
    stats = summary["stats"]

    with st.container(border=True):
        st.markdown("#### Student Profile")
        st.caption(f"Signed in as {user['email']}")
        with st.form("settings_profile_form"):
            c1, c2 = st.columns(2)
            full_name = c1.text_input("Full name", value=user["full_name"])
            major = c2.text_input("Department / Major", value=user["major"])
            goal = st.number_input("Daily study goal (hours)", min_value=0.5, max_value=16.0, value=float(user["daily_goal_hours"]), step=0.5)
            if st.form_submit_button("Save changes", type="primary"):
                try:
                    updated = db.update_profile(user["id"], full_name, major, float(goal))
                    st.session_state["user"] = updated
                    st.success("Profile updated.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    with st.container(border=True):
        st.markdown("#### Workspace Data")
        st.caption(f"{stats['total_tasks']} total tasks stored · {stats['completed_tasks']} completed")
        w1, w2 = st.columns(2)
        if w1.button("Load sample B.Tech CS tasks", use_container_width=True):
            count = db.seed_sample_data(user["id"])
            st.success(f"Loaded {count} sample tasks and 7-day study logs.")
            st.rerun()
        if w2.button(f"Clear completed ({stats['completed_tasks']})", disabled=(stats["completed_tasks"] == 0), use_container_width=True):
            removed = db.clear_completed_tasks(user["id"])
            st.success(f"Removed {removed} completed tasks.")
            st.rerun()

    with st.container(border=True):
        st.markdown("#### Session")
        if st.button("Sign out", use_container_width=False):
            st.session_state.clear()
            st.rerun()
