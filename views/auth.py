
"""Login and Create Account screen for TaskPilot."""

from pathlib import Path
import streamlit as st

from core import db

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_auth_screen() -> None:

    # Hide image toolbar and full-view option
    st.markdown(
        """
        <style>
        [data-testid="stImage"] button {
            display: none !important;
        }

        [data-testid="stImage"] [data-testid="stElementToolbar"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div style='height: 1.5rem;'></div>",
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.05, 1.25], gap="large")

    # LEFT SIDE
    with left:
        with st.container(border=True):

            # Logo and TaskPilot name
            logo_col, brand_col = st.columns(
                [0.18, 0.82],
                vertical_alignment="center",
                gap=None,
            )

            with logo_col:
                st.image(
                    str(ASSETS_DIR / "logo_icon.jpg"),
                    width=46,
                )

            with brand_col:
                st.markdown(
                    """
                    <div style="
                        display:flex;
                        align-items:center;
                        height:48px;
                        font-family:'Outfit',sans-serif;
                        font-size:24px;
                        font-weight:700;
                        color:#7652A5;
                        white-space:nowrap;
                        margin-left:-10px;
                        padding:0;
                    ">
                        TaskPilot
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown(
                "<div style='height:12px;'></div>",
                unsafe_allow_html=True,
            )

            # Robot mascot
            st.image(
                str(ASSETS_DIR / "mascot_hero.jpg"),
                use_container_width=True,
            )

            # Welcome heading
            st.markdown(
                """
                <div style="
                    text-align:center;
                    padding:0 0.5rem;
                    font-family:'Outfit',sans-serif;
                    font-size:20px;
                    font-weight:700;
                    color:#171324;
                ">
                    Plan Smart. Study Better. Achieve More.
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Description
            st.markdown(
                """
                <p style="
                    color:#6A647D;
                    font-size:13.5px;
                    margin-top:8px;
                    text-align:center;
                    line-height:1.6;
                ">
                    Organize assignments, build AI study schedules,
                    prioritize deadlines, and track your semester momentum.
                </p>
                """,
                unsafe_allow_html=True,
            )

            # Academic workspace label
            st.markdown(
                """
                <div style="
                    color:#6A647D;
                    font-size:12px;
                    font-weight:600;
                    margin-top:16px;
                    text-align:center;
                    padding-bottom:12px;
                ">
                    TaskPilot Academic Workspace
                </div>
                """,
                unsafe_allow_html=True,
            )

    # RIGHT SIDE
    with right:
        with st.container(border=True):

            sign_in_tab, register_tab = st.tabs(
                ["Sign in", "Create account"]
            )

            # SIGN IN TAB
            with sign_in_tab:

                st.markdown("### Welcome back")

                st.caption(
                    "Sign in to continue to your personal TaskPilot dashboard."
                )

                with st.form("login_form"):

                    email = st.text_input(
                        "Email address",
                        placeholder="student@university.edu",
                    )

                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password",
                    )

                    submitted = st.form_submit_button(
                        "Sign in to TaskPilot",
                        type="primary",
                        use_container_width=True,
                    )

                    if submitted:
                        try:
                            user = db.authenticate_user(
                                email,
                                password,
                            )

                            st.session_state["user"] = user
                            st.session_state["page"] = "Dashboard"

                            st.rerun()

                        except Exception as exc:
                            st.error(str(exc))

            # CREATE ACCOUNT TAB
            with register_tab:

                st.markdown("### Create your account")

                st.caption(
                    "Set up your student workspace in seconds — "
                    "all tasks stay saved privately."
                )

                with st.form("register_form"):

                    full_name = st.text_input(
                        "Full name",
                        placeholder="e.g., Puli Likhitha Lakshmi",
                    )

                    major = st.text_input(
                        "Department / Major",
                        value="Computer Science",
                    )

                    reg_email = st.text_input(
                        "Email address",
                        placeholder="student@university.edu",
                        key="reg_email",
                    )

                    reg_password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="At least 6 characters",
                        key="reg_pw",
                    )

                    reg_submit = st.form_submit_button(
                        "Create account",
                        type="primary",
                        use_container_width=True,
                    )

                    if reg_submit:
                        try:
                            user = db.register_user(
                                full_name,
                                reg_email,
                                reg_password,
                                major,
                            )

                            st.session_state["user"] = user
                            st.session_state["page"] = "Dashboard"

                            st.rerun()

                        except Exception as exc:
                            st.error(str(exc))
