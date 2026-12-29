"""Pydantic v2 models for TaskPilot data validation and structured AI responses."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field

TaskPriority = Literal["High", "Medium", "Low"]
TaskStatus = Literal["Pending", "In Progress", "Completed"]
TaskCategory = Literal["Assignment", "Exam", "Project", "Lab", "Reading"]

TASK_CATEGORIES: List[TaskCategory] = ["Assignment", "Exam", "Project", "Lab", "Reading"]
TASK_PRIORITIES: List[TaskPriority] = ["High", "Medium", "Low"]
TASK_STATUSES: List[TaskStatus] = ["Pending", "In Progress", "Completed"]


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=140)
    description: str = Field(default="", max_length=1000)
    subject: str = Field(..., min_length=1, max_length=60)
    category: TaskCategory = "Assignment"
    due_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    priority: TaskPriority = "Medium"
    status: TaskStatus = "Pending"
    estimated_minutes: int = Field(default=60, ge=5, le=1440)


class StudySessionItem(BaseModel):
    time_slot: str
    session_type: Literal["Study", "Break", "Revision", "Practice"]
    subject: str
    topic: str
    duration_minutes: int = Field(..., ge=5, le=360)
    strategy: str


class StudyDaySchedule(BaseModel):
    day_label: str
    date_hint: str
    focus_theme: str
    total_minutes: int = Field(..., ge=15)
    sessions: List[StudySessionItem]


class SubjectAllocationItem(BaseModel):
    subject: str
    total_minutes: int = Field(..., ge=10)
    percentage: float = Field(..., ge=0, le=100)
    difficulty_tag: str
    key_topics: List[str]


class GeneratedStudyPlan(BaseModel):
    overview: str
    recommended_break_pattern: str
    exam_readiness_tips: List[str]
    subject_allocations: List[SubjectAllocationItem]
    daily_schedule: List[StudyDaySchedule]


class DailyStudyTip(BaseModel):
    tip: str
    category: str


class PriorityRecommendation(BaseModel):
    task_id: int
    recommended_priority: TaskPriority
    urgency_rank: int = Field(..., ge=1)
    reason: str
    suggested_next_step: str


class SmartPriorityReport(BaseModel):
    summary: str
    focus_order_note: str
    recommendations: List[PriorityRecommendation]


class PlannerSubjectInput(BaseModel):
    name: str
    topics: str
    exam_date: str
    current_level: Literal["Beginner", "Intermediate", "Confident"]
    is_difficult: bool = False


class StudyPlanRequest(BaseModel):
    plan_title: str
    daily_study_hours: float = Field(..., ge=1, le=14)
    study_days: int = Field(..., ge=1, le=14)
    preferred_timings: str
    additional_notes: Optional[str] = ""
    subjects: List[PlannerSubjectInput]
