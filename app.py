
"""TaskPilot — AI-Powered Student Productivity Assistant.

Run locally with:
    streamlit run app.py
"""

import html
from pathlib import Path

import streamlit as st

from core import db
from views import (
    assistant,
    auth,
    dashboard,
    planner,
    priorities,
    progress,
    settings,
    tasks,
)

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

st.set_page_config(
    page_title="TaskPilot — Plan Smart. Study Better. Achieve More.",
    page_icon=str(ASSETS_DIR / "logo_icon.jpg"),
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Lavender Aesthetic CSS
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Outfit:wght@500;600;700&display=swap');

      :root {
        --primary-color: #9B7AE6;
      }

      html, body, [class*="css"] {
        font-family: 'DM Sans', system-ui, sans-serif;
        color: #171324;
      }

      .stApp {
        background-color: #F9F8FC;
      }

      section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #EAE6F2;
      }

      h1, h2, h3, h4 {
        font-family: 'Outfit', system-ui, sans-serif !important;
        color: #171324 !important;
      }

      div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border: 1px solid #EAE6F2 !important;
        border-radius: 16px !important;
        box-shadow: 0 1px 2px rgba(23, 19, 36, 0.03);
      }

      /* Primary buttons - Selected Navigation */
      button[kind="primary"] {
        background-color: #9B7AE6 !important;
        border-color: #9B7AE6 !important;
        color: #FFFFFF !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
      }

      button[kind="primary"]:hover {
        background-color: #7652A5 !important;
        border-color: #7652A5 !important;
      }

      /* Secondary buttons - Normal Navigation */
      button[kind="secondary"] {
        background-color: #FFFFFF !important;
        color: #514961 !important;
        border: 1px solid transparent !important;
        border-radius: 10px !important;
        transition: all 0.2s ease;
      }

      button[kind="secondary"]:hover {
        background-color: #F2EDFA !important;
        border-color: #D9C9F2 !important;
        color: #7652A5 !important;
      }

      /* Left-align sidebar navigation text and icons */
      section[data-testid="stSidebar"] .stButton > button {
          display: flex !important;
          justify-content: flex-start !important;
          text-align: left !important;
          min-height: 40px !important;
          padding-left: 16px !important;
          padding-top: 5px !important;
          padding-bottom: 5px !important;
      }

      section[data-testid="stSidebar"] .stButton > button > div {
          display: flex !important;
          justify-content: flex-start !important;
          width: 100% !important;
      }

      section[data-testid="stSidebar"] .stButton > button p {
          text-align: left !important;
          width: 100% !important;
      }

      /* Metric cards */
      div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #EAE6F2;
        border-radius: 14px;
        padding: 14px 16px;
      }

      /* Focus effects */
      button:focus-visible {
        box-shadow: 0 0 0 2px #D9C9F2 !important;
      }

      /* Links */
      a {
        color: #7652A5 !important;
      }

      /* Input focus */
      input:focus, textarea:focus {
        border-color: #9B7AE6 !important;
        box-shadow: 0 0 0 1px #9B7AE6 !important;
      }

      /* Compact sidebar spacing */
      section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
          gap: 0.4rem !important;
      }

      section[data-testid="stSidebar"] hr {
          margin-top: 5px !important;
          margin-bottom: 5px !important;
      }

      section[data-testid="stSidebar"] .stMarkdown p {
          margin-bottom: 2px !important;
      }

      section[data-testid="stSidebar"] .stButton {
          margin-top: 0 !important;
          margin-bottom: 0 !important;
      }

      /* Main dashboard top spacing */
      div[data-testid="stAppViewBlockContainer"] {
          padding-top: 0.5rem !important;
      }

      .main .block-container {
          padding-top: 0.5rem !important;
      }

      /* Sidebar top spacing */
      section[data-testid="stSidebar"] > div:first-child {
          padding-top: 0.25rem !important;
      }

      section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
          padding-top: 0.25rem !important;
      }

      /* Compact logo area */
      section[data-testid="stSidebar"] [data-testid="stImage"] {
          margin-top: 0 !important;
      }

      /* Profile avatar protection */
      .profile-avatar {
          width: 38px;
          min-width: 38px;
          height: 38px;
          min-height: 38px;
          flex: 0 0 38px;
          box-sizing: border-box;
          border-radius: 50%;
          overflow: visible;
          line-height: 1;
      }

    </style>
    """,
    unsafe_allow_html=True,
)

# Navigation pages and icons
NAV_ITEMS = [
    ("Dashboard", "🏠"),
    ("My Tasks", "📝"),
    ("AI Study Planner", "📅"),
    ("AI Assistant", "🧠"),
    ("Smart Priorities", "🎯"),
    ("Progress Tracker", "📊"),
    ("Settings", "⚙️"),
]

NAV_PAGES = [page for page, icon in NAV_ITEMS]


def main() -> None:
    db.init_db()

    user = st.session_state.get("user")

    if not user:
        auth.render_auth_screen()
        return

    current_page = st.session_state.get("page", "Dashboard")

    if current_page not in NAV_PAGES:
        current_page = "Dashboard"

    # Sidebar
    with st.sidebar:

        # TaskPilot Logo and Brand Header
        logo_col, name_col = st.columns(
            [1, 4],
            vertical_alignment="center",
            gap=None,
        )

        with logo_col:
            st.image(
                str(ASSETS_DIR / "logo_icon.jpg"),
                width=42,
            )

        with name_col:
            st.markdown(
                """
                <div style="
                    display:flex;
                    align-items:center;
                    height:48px;
                    font-family:'Outfit',sans-serif;
                    font-size:23px;
                    font-weight:700;
                    color:#7652A5;
                    white-space:nowrap;
                    margin-left:-8px;
                    padding:0;
                ">
                    TaskPilot
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            "<div style='height:2px;'></div>",
            unsafe_allow_html=True,
        )

        st.divider()

        # Navigation heading
        st.markdown(
            """
            <div style="
                font-size:11px;
                font-weight:700;
                color:#9990AA;
                letter-spacing:1.2px;
                padding:4px 0 12px 4px;
            ">
                WORKSPACE
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Custom clickable navigation menu
        selected = current_page

        for page, icon in NAV_ITEMS:

            is_active = selected == page

            if st.button(
                f"{icon}    {page}",
                key=f"nav_{page.lower().replace(' ', '_')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state["page"] = page
                st.rerun()

        st.markdown(
            "<div style='height:5px;'></div>",
            unsafe_allow_html=True,
        )

        st.divider()

        # User Profile - Name and Initials Only
        st.markdown(
            f"""
            <div style="
                display:flex;
                align-items:center;
                gap:10px;
                min-height:54px;
                padding:6px 0 8px;
                margin-bottom:2px;
                box-sizing:border-box;
                overflow:visible;
            ">
              <div class="profile-avatar" style="
                  background:#EFEAFC;
                  color:#7652A5;
                  display:flex;
                  align-items:center;
                  justify-content:center;
                  font-weight:700;
                  font-size:13px;
              ">
                {html.escape(user['initials'])}
              </div>

              <div style="
                  flex:1;
                  min-width:0;
                  font-size:13.5px;
                  font-weight:600;
                  color:#171324;
                  white-space:nowrap;
                  overflow:hidden;
                  text-overflow:ellipsis;
              ">
                {html.escape(user['full_name'])}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Extra space between profile and Sign Out
        st.markdown(
            "<div style='height:12px;'></div>",
            unsafe_allow_html=True,
        )

        # Sign Out Button
        if st.button(
            "Sign out",
            use_container_width=True,
            type="secondary",
        ):
            st.session_state.clear()
            st.rerun()

    # Get the currently selected page
    selected = st.session_state.get("page", "Dashboard")

    # Breadcrumb Header
    st.markdown(
        f"""
        <div style="
            font-size:14px;
            margin-bottom:10px;
        ">
            <span style="color:#6A647D;">TaskPilot</span>
            <span style="color:#C6C0D4;margin:0 8px;">/</span>
            <strong style="color:#7652A5;">
                {html.escape(selected)}
            </strong>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Page Navigation
    if selected == "Dashboard":
        dashboard.render_dashboard(user)

    elif selected == "My Tasks":
        tasks.render_tasks(user)

    elif selected == "AI Study Planner":
        planner.render_planner(user)

    elif selected == "AI Assistant":
        assistant.render_assistant(user)

    elif selected == "Smart Priorities":
        priorities.render_priorities(user)

    elif selected == "Progress Tracker":
        progress.render_progress_tracker(user)

    elif selected == "Settings":
        settings.render_settings(user)


if __name__ == "__main__":
    main()
