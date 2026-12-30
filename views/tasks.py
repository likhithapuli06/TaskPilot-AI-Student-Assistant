
"""Module B: My Tasks full CRUD view backed by SQLite and Pydantic validation."""

from datetime import date
import html
from pathlib import Path
import streamlit as st

from core import db
from core.models import (
    TASK_CATEGORIES,
    TASK_PRIORITIES,
    TASK_STATUSES,
    TaskCreate,
)

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_tasks(user: dict) -> None:

    st.markdown("## My Tasks")

    st.caption(
        "Organize assignments, exams, projects, labs, "
        "and readings in SQLite."
    )

    # --------------------------------------------------
    # ADD TASK
    # --------------------------------------------------

    with st.expander(
        "Add a new task",
        expanded=False
    ):

        with st.form(
            "create_task_form",
            clear_on_submit=True
        ):

            c1, c2 = st.columns([2, 1])

            title = c1.text_input(
                "Task title",
                placeholder="e.g., Revise CPU Scheduling"
            )

            category = c2.selectbox(
                "Category",
                TASK_CATEGORIES
            )

            description = st.text_area(
                "Description",
                height=70
            )

            r1, r2, r3, r4 = st.columns(4)

            subject = r1.text_input(
                "Subject",
                value="Operating Systems"
            )

            due_date = r2.date_input(
                "Due date",
                value=date.today()
            )

            priority = r3.selectbox(
                "Priority",
                TASK_PRIORITIES,
                index=1
            )

            est_mins = r4.number_input(
                "Est. minutes",
                min_value=5,
                max_value=1440,
                value=60,
                step=5
            )

            status = st.selectbox(
                "Status",
                TASK_STATUSES,
                index=0
            )

            if st.form_submit_button(
                "Create task",
                type="primary"
            ):

                clean_title = title.strip()
                clean_subject = subject.strip()

                if len(clean_title) < 2:

                    st.warning(
                        "Please enter a task title "
                        "with at least 2 characters."
                    )

                elif not clean_subject:

                    st.warning(
                        "Please enter a subject."
                    )

                else:

                    try:

                        payload = TaskCreate(
                            title=clean_title,
                            description=description.strip(),
                            subject=clean_subject,
                            category=category,
                            due_date=due_date.isoformat(),
                            priority=priority,
                            status=status,
                            estimated_minutes=int(est_mins),
                        )

                        db.create_task(
                            user["id"],
                            payload
                        )

                        st.success(
                            f"Added '{payload.title}'."
                        )

                        st.rerun()

                    except Exception as exc:

                        st.error(
                            f"Could not create task: {exc}"
                        )

    # --------------------------------------------------
    # FILTERS
    # --------------------------------------------------

    all_tasks = db.list_tasks(user["id"])

    f1, f2, f3, f4, f5 = st.columns(
        [1.8, 1, 1, 1, 1.1]
    )

    search = f1.text_input(
        "Search",
        placeholder="Title, subject, or category..."
    )

    cat_filter = f2.selectbox(
        "Category ",
        ["All"] + TASK_CATEGORIES
    )

    subj_filter = f3.text_input(
        "Subject",
        placeholder="Enter subject..."
    )

    prio_filter = f4.selectbox(
        "Priority ",
        ["All"] + TASK_PRIORITIES
    )

    sort_by = f5.selectbox(
        "Sort",
        [
            "Deadline soonest",
            "Deadline latest",
            "Highest priority"
        ]
    )

    status_filter = st.radio(
        "Status filter",
        ["All"] + TASK_STATUSES,
        horizontal=True,
        label_visibility="collapsed",
    )

    # Apply filters
    tasks = db.list_tasks(
        user["id"],
        search=search,
        priority=prio_filter,
        subject=(
            subj_filter.strip()
            if subj_filter.strip()
            else "All"
        ),
        category=cat_filter,
        status=status_filter,
        sort_by=sort_by,
    )

    # --------------------------------------------------
    # EMPTY STATE
    # --------------------------------------------------

    if not tasks:

        with st.container(border=True):

            ec1, ec2, ec3 = st.columns([1, 1, 1])

            with ec2:

                st.image(
                    str(ASSETS_DIR / "mascot_empty.jpg"),
                    width=150
                )

                st.markdown("**No tasks found**")

                st.caption(
                    "Try adjusting filters or create "
                    "a new task above."
                )

        return

    today_str = date.today().isoformat()

    # --------------------------------------------------
    # DISPLAY TASKS
    # --------------------------------------------------

    for task in tasks:

        is_done = task["status"] == "Completed"

        is_overdue = (
            not is_done
            and task["due_date"] < today_str
        )

        with st.container(border=True):

            col_main, col_meta, col_actions = st.columns(
                [2.6, 1.6, 1.1],
                vertical_alignment="center"
            )

            # Task information
            with col_main:

                desc_part = (
                    f" · {html.escape(task['description'])}"
                    if task["description"]
                    else ""
                )

                st.markdown(
                    f"**{'~~' if is_done else ''}"
                    f"{html.escape(task['title'])}"
                    f"{'~~' if is_done else ''}**  \n"
                    f"<span style='color:#6A647D;font-size:12.5px'>"
                    f"{html.escape(task['subject'])} · "
                    f"{html.escape(task['category'])}"
                    f"{desc_part}</span>",
                    unsafe_allow_html=True,
                )

            # Task metadata
            with col_meta:

                due_color = (
                    "#B91C47"
                    if is_overdue
                    else "#5A546E"
                )

                st.markdown(
                    f"<span style='color:{due_color};"
                    f"font-size:12.5px;font-weight:600'>"
                    f"{'Overdue · ' if is_overdue else ''}"
                    f"{task['due_date']}</span><br/>"
                    f"<span style='color:#6A647D;font-size:12px'>"
                    f"{task['priority']} · "
                    f"{task['status']} · "
                    f"{task['estimated_minutes']}m</span>",
                    unsafe_allow_html=True,
                )

            # Task actions
            with col_actions:

                a1, a2 = st.columns(2)

                btn_lbl = (
                    "Undo"
                    if is_done
                    else "Done"
                )

                if a1.button(
                    btn_lbl,
                    key=f"t_toggle_{task['id']}",
                    use_container_width=True
                ):

                    db.update_task(
                        user["id"],
                        task["id"],
                        status=(
                            "Pending"
                            if is_done
                            else "Completed"
                        )
                    )

                    st.rerun()

                if a2.button(
                    "Del",
                    key=f"t_del_{task['id']}",
                    use_container_width=True
                ):

                    db.delete_task(
                        user["id"],
                        task["id"]
                    )

                    st.rerun()

            # --------------------------------------------------
            # EDIT TASK
            # --------------------------------------------------

            with st.expander("Edit task"):

                with st.form(
                    f"edit_task_{task['id']}"
                ):

                    et1, et2 = st.columns([2, 1])

                    e_title = et1.text_input(
                        "Title",
                        value=task["title"]
                    )

                    e_cat = et2.selectbox(
                        "Category",
                        TASK_CATEGORIES,
                        index=TASK_CATEGORIES.index(
                            task["category"]
                        )
                    )

                    e_desc = st.text_area(
                        "Description",
                        value=task["description"],
                        height=60
                    )

                    er1, er2, er3, er4 = st.columns(4)

                    e_subj = er1.text_input(
                        "Subject",
                        value=task["subject"]
                    )

                    e_due = er2.date_input(
                        "Due",
                        value=date.fromisoformat(
                            task["due_date"]
                        )
                    )

                    e_prio = er3.selectbox(
                        "Priority",
                        TASK_PRIORITIES,
                        index=TASK_PRIORITIES.index(
                            task["priority"]
                        )
                    )

                    e_status = er4.selectbox(
                        "Status",
                        TASK_STATUSES,
                        index=TASK_STATUSES.index(
                            task["status"]
                        )
                    )

                    e_est = st.number_input(
                        "Minutes",
                        min_value=5,
                        max_value=1440,
                        value=int(task["estimated_minutes"])
                    )

                    if st.form_submit_button(
                        "Save changes",
                        type="primary"
                    ):

                        clean_title = e_title.strip()
                        clean_subject = e_subj.strip()

                        if len(clean_title) < 2:

                            st.warning(
                                "Task title must contain "
                                "at least 2 characters."
                            )

                        elif not clean_subject:

                            st.warning(
                                "Please enter a subject."
                            )

                        else:

                            try:

                                db.update_task(
                                    user["id"],
                                    task["id"],
                                    title=clean_title,
                                    description=e_desc.strip(),
                                    subject=clean_subject,
                                    category=e_cat,
                                    due_date=e_due.isoformat(),
                                    priority=e_prio,
                                    status=e_status,
                                    estimated_minutes=int(e_est),
                                )

                                st.success(
                                    "Task updated."
                                )

                                st.rerun()

                            except Exception as exc:

                                st.error(
                                    f"Could not update task: {exc}"
                                )
