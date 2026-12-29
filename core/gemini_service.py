"""Google Gemini API service using google-genai SDK and Pydantic structured outputs."""

from __future__ import annotations

import os
from typing import Any, Dict, List

from dotenv import load_dotenv
from google import genai
from google.genai import types

from core.models import (
    DailyStudyTip,
    GeneratedStudyPlan,
    SmartPriorityReport,
    StudyPlanRequest,
)

load_dotenv()


def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "YOUR_GEMINI_API_KEY":
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Copy .env.example to .env and add your Gemini API key."
        )
    return genai.Client(api_key=api_key)


def _get_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-helium").strip() or "gemini-helium"


def generate_study_plan(request: StudyPlanRequest, today_date: str) -> GeneratedStudyPlan:
    client = _get_client()
    subject_lines = []
    for i, s in enumerate(request.subjects, start=1):
        subject_lines.append(
            f"{i}. Subject: {s.name}\n"
            f"   - Topics: {s.topics}\n"
            f"   - Exam Date: {s.exam_date}\n"
            f"   - Level: {s.current_level}\n"
            f"   - Difficult: {'Yes (extra time & practice)' if s.is_difficult else 'No'}"
        )

    prompt = (
        f"Create a personalized {request.study_days}-day college study plan starting from {today_date}.\n"
        f"Plan Title: {request.plan_title}\n"
        f"Daily Study Hours: {request.daily_study_hours}h ({round(request.daily_study_hours * 60)} min focused study + breaks)\n"
        f"Preferred Timings: {request.preferred_timings}\n"
        f"Notes: {request.additional_notes or 'None'}\n\n"
        f"Subjects:\n" + "\n".join(subject_lines) + "\n\n"
        "Include Study, Break, Revision, and Practice sessions across all days. "
        "Allocate more time to difficult subjects, Beginner level, and nearer exam dates."
    )

    response = client.models.generate_content(
        model=_get_model(),
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are TaskPilot, an academic study planner for college students. "
                "Produce realistic, balanced study schedules with concrete topics and active recall."
            ),
            response_mime_type="application/json",
            response_schema=GeneratedStudyPlan,
        ),
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty study plan response.")
    return GeneratedStudyPlan.model_validate_json(response.text)


def generate_daily_tip(subjects: List[str], pending_count: int) -> DailyStudyTip:
    client = _get_client()
    subj_ctx = ", ".join(subjects[:5]) if subjects else "Computer Science coursework"
    response = client.models.generate_content(
        model=_get_model(),
        contents=f"Give one concise practical study tip for a student with {pending_count} pending tasks in: {subj_ctx}.",
        config=types.GenerateContentConfig(
            system_instruction="You are TaskPilot. Return one crisp 1-2 sentence study tip with no emojis.",
            response_mime_type="application/json",
            response_schema=DailyStudyTip,
        ),
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty study tip.")
    return DailyStudyTip.model_validate_json(response.text)


def chat_with_assistant(
    student_name: str,
    major: str,
    user_message: str,
    history: List[Dict[str, str]],
    open_tasks: List[Dict[str, Any]],
) -> str:
    client = _get_client()
    task_lines = (
        "\n".join(
            f"- {t['title']} ({t['subject']}, {t['category']}, due {t['due_date']}, {t['priority']} priority)"
            for t in open_tasks[:10]
        )
        or "No open tasks yet."
    )
    transcript = "\n".join(
        f"{'Student' if m['role'] == 'user' else 'TaskPilot'}: {m['content']}"
        for m in history[-8:]
    )
    prompt = f"{transcript}\nStudent: {user_message}".strip()

    response = client.models.generate_content(
        model=_get_model(),
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=(
                f"You are TaskPilot AI Assistant for {student_name} ({major}). "
                f"Answer clearly and practically. Active tasks context:\n{task_lines}"
            ),
        ),
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty reply.")
    return response.text.strip()


def analyze_smart_priorities(today_date: str, open_tasks: List[Dict[str, Any]]) -> SmartPriorityReport:
    client = _get_client()
    task_text = "\n".join(
        f"ID {t['id']}: {t['title']} | {t['subject']} | {t['category']} | "
        f"Due {t['due_date']} | Priority {t['priority']} | Status {t['status']} | {t['estimated_minutes']}m"
        for t in open_tasks
    )
    response = client.models.generate_content(
        model=_get_model(),
        contents=f"Today is {today_date}. Rank these pending academic tasks by urgency and impact:\n{task_text}",
        config=types.GenerateContentConfig(
            system_instruction="You are TaskPilot Smart Priorities engine. Rank tasks objectively with clear next steps.",
            response_mime_type="application/json",
            response_schema=SmartPriorityReport,
        ),
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty priority report.")
    return SmartPriorityReport.model_validate_json(response.text)
