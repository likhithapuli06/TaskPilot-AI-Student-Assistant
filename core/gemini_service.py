
"""Google Gemini API service using google-genai SDK and Pydantic structured outputs."""

from __future__ import annotations

import os
import time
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
            "GEMINI_API_KEY is not configured. "
            "Copy .env.example to .env and add your Gemini API key."
        )

    return genai.Client(api_key=api_key)


def _get_model() -> str:
    return os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    ).strip()


def generate_study_plan(
    request: StudyPlanRequest,
    today_date: str
) -> GeneratedStudyPlan:

    client = _get_client()

    subject_lines = []

    for i, subject in enumerate(request.subjects, start=1):
        subject_lines.append(
            f"{i}. {subject.name}\n"
            f"Topics: {subject.topics}\n"
            f"Exam date: {subject.exam_date}\n"
            f"Current level: {subject.current_level}\n"
            f"Difficult subject: "
            f"{'Yes' if subject.is_difficult else 'No'}"
        )

    prompt = f"""
Create a practical {request.study_days}-day college study plan.

START DATE: {today_date}
PLAN TITLE: {request.plan_title}
DAILY STUDY HOURS: {request.daily_study_hours}
PREFERRED TIMINGS: {request.preferred_timings}
ADDITIONAL NOTES: {request.additional_notes or "None"}

SUBJECTS:
{chr(10).join(subject_lines)}

REQUIREMENTS:
1. Generate exactly {request.study_days} days.
2. Include approximately 3-4 sessions per day.
3. Include Study, Break, Revision and Practice sessions throughout the plan.
4. Give more time to difficult subjects and subjects with nearer exams.
5. Use the actual topics provided by the student.
6. Keep session strategies short and practical (maximum 12 words).
7. Keep the overview below 60 words.
8. Provide a maximum of 4 exam readiness tips.
9. Provide one subject allocation for each subject.
10. Ensure daily study time is realistic and follows the requested hours.
11. Avoid unnecessary explanations.
"""

    start_time = time.perf_counter()

    try:
        response = client.models.generate_content(
            model=_get_model(),
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are TaskPilot, an efficient academic study planner. "
                    "Create realistic, balanced study schedules for college students. "
                    "Use active recall, revision and practice. "
                    "Return only valid structured JSON matching the given schema."
                ),
                response_mime_type="application/json",
                response_json_schema=GeneratedStudyPlan.model_json_schema(),
                max_output_tokens=8192,
                thinking_config=types.ThinkingConfig(
                    thinking_level=types.ThinkingLevel.MINIMAL
                ),
            ),
        )

        elapsed_time = time.perf_counter() - start_time

        print(
            f"[TaskPilot] Gemini API generation: "
            f"{elapsed_time:.2f} seconds"
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty study plan response."
            )

        return GeneratedStudyPlan.model_validate_json(response.text)

    except Exception as exc:
        print(
            f"[TaskPilot] Study Planner Gemini error: "
            f"{type(exc).__name__}: {exc}"
        )

        raise RuntimeError(
            f"Could not generate study plan: {exc}"
        ) from exc


def generate_daily_tip(
    subjects: List[str],
    pending_count: int
) -> DailyStudyTip:

    client = _get_client()

    subject_context = (
        ", ".join(subjects[:5])
        if subjects
        else "Computer Science coursework"
    )

    response = client.models.generate_content(
        model=_get_model(),
        contents=(
            f"Give one concise practical study tip for a student "
            f"with {pending_count} pending tasks in: {subject_context}."
        ),
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are TaskPilot. Return one crisp 1-2 sentence "
                "study tip with no emojis."
            ),
            response_mime_type="application/json",
            response_schema=DailyStudyTip,
        ),
    )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty study tip."
        )

    return DailyStudyTip.model_validate_json(response.text)


def chat_with_assistant(
    student_name: str,
    major: str,
    user_message: str,
    history: List[Dict[str, str]],
    open_tasks: List[Dict[str, Any]],
) -> str:

    client = _get_client()

    if not user_message or not user_message.strip():
        raise ValueError(
            "Please enter a message before sending."
        )

    task_lines = (
        "\n".join(
            f"- {task['title']} ({task['subject']}, "
            f"{task['category']}, due {task['due_date']}, "
            f"{task['priority']} priority)"
            for task in open_tasks[:10]
        )
        or "No open tasks yet."
    )

    transcript = "\n".join(
        f"{'Student' if message['role'] == 'user' else 'TaskPilot'}: "
        f"{message['content']}"
        for message in history[-8:]
        if message.get("content", "").strip()
    )

    prompt = (
        f"{transcript}\nStudent: {user_message.strip()}"
        if transcript
        else user_message.strip()
    )

    try:
        response = client.models.generate_content(
            model=_get_model(),
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    f"You are TaskPilot AI Assistant for "
                    f"{student_name} ({major}). "
                    "Answer clearly, accurately and practically. "
                    "Explain difficult concepts in simple language. "
                    "Use examples when helpful. "
                    "Keep answers relevant to the student's question. "
                    f"Active tasks context:\n{task_lines}"
                ),
                thinking_config=types.ThinkingConfig(
                    thinking_level=types.ThinkingLevel.MINIMAL
                ),
            ),
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty reply."
            )

        return response.text.strip()

    except Exception as exc:
        print(
            f"[TaskPilot] Gemini Assistant error: "
            f"{type(exc).__name__}: {exc}"
        )

        raise RuntimeError(
            f"AI Assistant could not generate a reply: {exc}"
        ) from exc


def analyze_smart_priorities(
    today_date: str,
    open_tasks: List[Dict[str, Any]]
) -> SmartPriorityReport:

    client = _get_client()

    task_text = "\n".join(
        f"ID {task['id']}: {task['title']} | "
        f"{task['subject']} | {task['category']} | "
        f"Due {task['due_date']} | "
        f"Priority {task['priority']} | "
        f"Status {task['status']} | "
        f"{task['estimated_minutes']}m"
        for task in open_tasks
    )

    response = client.models.generate_content(
        model=_get_model(),
        contents=(
            f"Today is {today_date}. "
            f"Rank these pending academic tasks by urgency and impact:\n"
            f"{task_text}"
        ),
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are TaskPilot Smart Priorities engine. "
                "Rank tasks objectively with clear next steps."
            ),
            response_mime_type="application/json",
            response_schema=SmartPriorityReport,
        ),
    )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty priority report."
        )

    return SmartPriorityReport.model_validate_json(response.text)
