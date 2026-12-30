
"""AI Assistant multi-turn chat view backed by Gemini and SQLite history."""

from pathlib import Path
import streamlit as st

from core import db, gemini_service

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_assistant(user: dict) -> None:

    hc1, hc2 = st.columns(
        [3.5, 1],
        vertical_alignment="bottom"
    )

    hc1.markdown("## AI Assistant")

    hc1.caption(
        "Ask about concepts, exam prep, or how to tackle "
        "your pending assignments."
    )

    messages = db.list_chat_messages(user["id"])

    if messages and hc2.button(
        "Clear chat",
        use_container_width=True
    ):
        db.clear_chat_messages(user["id"])
        st.rerun()

    # Welcome screen
    if not messages:

        with st.container(border=True):

            st.image(
                str(ASSETS_DIR / "mascot_hero.jpg"),
                width=180
            )

            first_name = user["full_name"].split()[0]

            st.markdown(
                f"### Hi {first_name}, "
                "how can I help you study today?"
            )

            st.caption(
                "I can see your active tasks so my answers "
                "stay tailored to your upcoming deadlines."
            )

    # Display previous conversation
    for msg in messages:

        avatar = (
            str(ASSETS_DIR / "logo_icon.jpg")
            if msg["role"] == "assistant"
            else None
        )

        with st.chat_message(
            msg["role"],
            avatar=avatar
        ):
            st.markdown(msg["content"])

    # Chat input
    prompt = st.chat_input(
        "Ask a study question, request a quiz, or plan a topic..."
    )

    if prompt:

        prompt = prompt.strip()

        if not prompt:
            st.warning(
                "Please enter a message before sending."
            )
            return

        # Save user message
        db.add_chat_message(
            user["id"],
            "user",
            prompt
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        # Get active tasks
        open_tasks = [
            task
            for task in db.list_tasks(user["id"])
            if task["status"] != "Completed"
        ]

        # Generate assistant reply
        with st.chat_message(
            "assistant",
            avatar=str(ASSETS_DIR / "logo_icon.jpg")
        ):

            with st.spinner("Thinking..."):

                try:

                    reply = gemini_service.chat_with_assistant(
                        student_name=user["full_name"],
                        major=user["major"],
                        user_message=prompt,
                        history=messages,
                        open_tasks=open_tasks,
                    )

                    st.markdown(reply)

                    db.add_chat_message(
                        user["id"],
                        "assistant",
                        reply
                    )

                except Exception as exc:

                    print(
                        f"[TaskPilot] Assistant view error: "
                        f"{type(exc).__name__}: {exc}"
                    )

                    st.error(str(exc))
