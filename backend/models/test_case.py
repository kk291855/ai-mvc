from typing import List
from pydantic import BaseModel


class TestStep(BaseModel):
    description: str
    code_line: str


class TestCase(BaseModel):
    test_id: str
    name: str
    category: str  # smoke / functional / edge_case
    priority: int  # 1=高 2=中 3=低
    description: str
    steps: List[TestStep] = []
    full_code: str
    estimated_duration_s: int = 10
