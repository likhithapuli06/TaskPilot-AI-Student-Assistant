"""Module C: AI Study Planner powered by Google Gemini, Plotly, and ReportLab PDF export."""

from datetime import date, timedelta
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from core import db, gemini_service, pdf_export
from core.models import PlannerSubjectInput, StudyPlanRequest, TaskCreate

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def render_planner(user: dict) -> None:
    st.markdown("## AI Study Planner")
    st.caption("Generate a personalized study schedule with Gemini, complete with breaks, revision, practice, and PDF export.")

    left, right = st.columns([1.05, 1.35], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### Plan details")
            plan_title = st.text_input("Plan title", value="Mid-Semester Exam Sprint")
            pc1, pc2 = st.columns(2)
            daily_hours = pc1.number_input("Hours per day", min_value=1.0, max_value=12.0, value=4.0, step=0.5)
            study_days = pc2.selectbox("Duration (days)", [3, 5, 7, 10, 14], index=1)
            preferred = st.text_input("Preferred timings", value="Morning (8 AM - 12 PM) & Evening Review")
            notes = st.text_area("Additional notes (optional)", height=60, placeholder="Keep Sunday lighter, add mock tests...")

            num_subjects = st.number_input("Number of subjects", min_value=1, max_value=8, value=3, step=1)
            default_subjects = [
                ("Machine Learning", "Gradient descent, backpropagation, regularization", 7, "Intermediate", True),
                ("Operating Systems", "CPU scheduling, deadlocks, paging, virtual memory", 10, "Beginner", True),
                ("DBMS", "Normalization to BCNF, B+ trees, ACID transactions", 12, "Confident", False),
            ]
            subjects = []
            for i in range(int(num_subjects)):
                d_name, d_topics, d_days, d_level, d_diff = (
                    default_subjects[i] if i < len(default_subjects) else ("", "", 14, "Intermediate", False)
                )
                with st.expander(f"Subject {i + 1}: {d_name or 'New subject'}", expanded=(i < 2)):
                    s_name = st.text_input("Subject name", value=d_name, key=f"pl_name_{i}")
                    s_topics = st.text_area("Topics", value=d_topics, height=58, key=f"pl_topics_{i}")
                    sc1, sc2 = st.columns(2)
                    s_exam = sc1.date_input("Exam date", value=date.today() + timedelta(days=d_days), key=f"pl_date_{i}")
                    s_lvl = sc2.selectbox("Preparation level", ["Beginner", "Intermediate", "Confident"], index=["Beginner", "Intermediate", "Confident"].index(d_level), key=f"pl_lvl_{i}")
                    s_diff = st.checkbox("Mark as difficult subject", value=d_diff, key=f"pl_diff_{i}")
                    subjects.append(
                        PlannerSubjectInput(
                            name=s_name.strip(),
                            topics=s_topics.strip(),
                            exam_date=s_exam.isoformat(),
                            current_level=s_lvl,
                            is_difficult=s_diff,
                        )
                    )

            if st.button("Generate study plan", type="primary", use_container_width=True):
                if any(not s.name or not s.topics for s in subjects):
                    st.error("Please fill in both name and topics for every subject.")
                else:
                    with st.spinner("Generating your personalized schedule with Gemini..."):
                        try:
                            req = StudyPlanRequest(
                                plan_title=plan_title.strip(),
                                daily_study_hours=float(daily_hours),
                                study_days=int(study_days),
                                preferred_timings=preferred.strip(),
                                additional_notes=notes.strip(),
                                subjects=subjects,
                            )
                            generated = gemini_service.generate_study_plan(req, date.today().isoformat())
                            saved = db.save_study_plan(user["id"], req.plan_title, req.model_dump(), generated.model_dump())
                            st.session_state["selected_plan_id"] = saved["id"]
                            st.success(f"Generated and saved '{saved['title']}'.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))

        saved_plans = db.list_study_plans(user["id"])
        if saved_plans:
            with st.container(border=True):
                st.markdown(f"#### Saved Plans ({len(saved_plans)})")
                for p in saved_plans:
                    sp1, sp2 = st.columns([3, 1], vertical_alignment="center")
                    if sp1.button(p["title"], key=f"sel_plan_{p['id']}", use_container_width=True):
                        st.session_state["selected_plan_id"] = p["id"]
                        st.rerun()
                    if sp2.button("Del", key=f"del_plan_{p['id']}", use_container_width=True):
                        db.delete_study_plan(user["id"], p["id"])
                        st.rerun()

    with right:
        saved_plans = db.list_study_plans(user["id"])
        if not saved_plans:
            with st.container(border=True):
                st.image(str(ASSETS_DIR / "mascot_planner.jpg"), use_container_width=True)
                st.markdown("### Ready to plan your next study sprint")
                st.caption("Enter your subjects, topics, exam dates, and daily hours on the left to generate a structured schedule.")
            return

        selected_id = st.session_state.get("selected_plan_id")
        active = next((p for p in saved_plans if p["id"] == selected_id), saved_plans[0])
        plan = active["plan"]
        req = active["input"]

        with st.container(border=True):
            st.caption(f"{req['study_days']} Days · {req['daily_study_hours']} hrs/day · {req['preferred_timings']}")
            st.markdown(f"### {active['title']}")
            st.write(plan["overview"])
            st.caption(f"**Break cadence:** {plan['recommended_break_pattern']}")

            ac1, ac2 = st.columns(2)
            pdf_bytes = pdf_export.build_study_plan_pdf(active)
            ac1.download_button(
                "Export PDF (ReportLab)",
                data=pdf_bytes,
                file_name=f"{active['title'].lower().replace(' ', '-')}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
            if ac2.button("Add sessions to My Tasks", use_container_width=True):
                added = 0
                for idx, day in enumerate(plan["daily_schedule"]):
                    due = (date.today() + timedelta(days=idx)).isoformat()
                    for sess in day["sessions"]:
                        if sess["session_type"] == "Break":
                            continue
                        cat = "Exam" if sess["session_type"] == "Practice" else ("Reading" if sess["session_type"] == "Revision" else "Assignment")
                        prio = "High" if sess["session_type"] in ("Practice", "Revision") else "Medium"
                        db.create_task(
                            user["id"],
                            TaskCreate(
                                title=f"{sess['session_type']}: {sess['topic']}"[:140],
                                description=f"{active['title']} ({day['day_label']}, {sess['time_slot']}). {sess['strategy']}",
                                subject=sess["subject"][:60],
                                category=cat,
                                due_date=due,
                                priority=prio,
                                status="Pending",
                                estimated_minutes=max(10, min(480, int(sess["duration_minutes"]))),
                            ),
                        )
                        added += 1
                st.success(f"Added {added} study sessions to My Tasks.")

        with st.container(border=True):
            st.markdown("#### Subject Time Allocation")
            df_alloc = pd.DataFrame(plan["subject_allocations"])
            fig_alloc = px.bar(
                df_alloc,
                x="percentage",
                y="subject",
                orientation="h",
                color="subject",
                color_discrete_sequence=["#6D28D9", "#8B5CF6", "#B69CE0", "#D8C7EE", "#E4B8D1"],
                labels={"percentage": "Share (%)", "subject": ""},
            )
            fig_alloc.update_layout(height=230, margin=dict(l=10, r=10, t=10, b=10), showlegend=False, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF")
            st.plotly_chart(fig_alloc, use_container_width=True)

        with st.container(border=True):
            st.markdown("#### Daily Schedule")
            day_tabs = st.tabs([d["day_label"] for d in plan["daily_schedule"]])
            for tab, day in zip(day_tabs, plan["daily_schedule"]):
                with tab:
                    st.caption(f"{day['date_hint']} · {day['focus_theme']} · {day['total_minutes']} min focused")
                    df_sessions = pd.DataFrame(day["sessions"])[
                        ["time_slot", "session_type", "subject", "topic", "duration_minutes", "strategy"]
                    ]
                    df_sessions.columns = ["Time", "Type", "Subject", "Topic", "Minutes", "Strategy"]
                    st.dataframe(df_sessions, use_container_width=True, hide_index=True)

        if plan.get("exam_readiness_tips"):
            with st.container(border=True):
                st.markdown("#### Preparation Tips")
                for i, tip in enumerate(plan["exam_readiness_tips"], start=1):
                    st.markdown(f"**{i:02d}.** {tip}")
