from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from models.page_analysis import PageAnalysis
from models.test_case import TestCase


class TaskStatus(str, Enum):
    PENDING = "pending"
    CRAWLING = "crawling"
    GENERATING = "generating"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class TestResult(BaseModel):
    test_id: str
    test_name: str
    status: str  # passed / failed / error / timeout
    duration_ms: int = 0
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    log_lines: List[str] = []


class Task(BaseModel):
    task_id: str
    url: str
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime
    page_analysis: Optional[PageAnalysis] = None
    test_cases: List[TestCase] = []
    test_results: List[TestResult] = []
    error: Optional[str] = None
    total_duration_ms: Optional[int] = None
