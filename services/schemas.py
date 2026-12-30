"""Проверка структурированного ответа модели."""
from pydantic import BaseModel, Field


class Week(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    practice: str = Field(min_length=1, max_length=500)
    project: str = Field(min_length=1, max_length=500)


class StudyPlan(BaseModel):
    weeks: list[Week] = Field(min_length=1, max_length=12)


class QuizQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    options: list[str] = Field(min_length=4, max_length=4)
    correct: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=1, max_length=500)


class QuizSet(BaseModel):
    questions: list[QuizQuestion] = Field(min_length=5, max_length=5)


class TaskVariant(BaseModel):
    scenario: str = Field(min_length=1, max_length=500)


class ReviewReport(BaseModel):
    logic: str = Field(min_length=1, max_length=1500)
    naming: str = Field(min_length=1, max_length=800)
    repetition: str = Field(min_length=1, max_length=800)
    good: str = Field(min_length=1, max_length=800)
    improvement: str = Field(min_length=1, max_length=1500)
