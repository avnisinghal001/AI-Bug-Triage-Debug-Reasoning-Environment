from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class DifficultyLevel(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class BugCategory(str, Enum):
    FRONTEND_CRASH = "frontend_crash"
    BACKEND_API_FAILURE = "backend_api_failure"
    DATABASE_ISSUE = "database_issue"
    NULL_REFERENCE_BUG = "null_reference_bug"
    AUTH_BUG = "auth_bug"
    PERFORMANCE_ISSUE = "performance_issue"
    MEMORY_LEAK = "memory_leak"
    SECURITY_VULNERABILITY = "security_vulnerability"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Team(str, Enum):
    FRONTEND_TEAM = "frontend_team"
    BACKEND_TEAM = "backend_team"
    DATABASE_TEAM = "database_team"
    PLATFORM_TEAM = "platform_team"
    SECURITY_TEAM = "security_team"


class ResetRequest(BaseModel):
    difficulty: DifficultyLevel = Field(
        DifficultyLevel.EASY,
        description="Difficulty level of the task"
    )
    task_id: Optional[str] = Field(None, description="Specific task ID to load")


class ResetResponse(BaseModel):
    episode_id: str
    task_id: str
    difficulty: str
    message: str


class StateResponse(BaseModel):
    episode_id: str
    task_id: str
    difficulty: str
    bug_report: str
    context: str
    allowed_categories: List[str]
    allowed_priorities: List[str]
    allowed_routes: List[str]
    done: bool
    current_step: int
    max_steps: int


class AgentAction(BaseModel):
    category: str = Field(..., description="Bug category classification")
    priority: str = Field(..., description="Priority level")
    route_to: str = Field(..., description="Team to route the bug to")
    fix_suggestion: Optional[str] = Field("", description="Suggested fix for the bug")


class StepRequest(BaseModel):
    episode_id: str
    action: AgentAction


class FeedbackDetail(BaseModel):
    category_correct: Optional[bool] = None
    priority_correct: Optional[bool] = None
    route_correct: Optional[bool] = None
    fix_keywords_matched: Optional[List[str]] = None
    fix_score: Optional[float] = None
    category_score: Optional[float] = None
    priority_score: Optional[float] = None
    route_score: Optional[float] = None


class StepResponse(BaseModel):
    episode_id: str
    reward: float
    done: bool
    feedback: FeedbackDetail
    message: str


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
