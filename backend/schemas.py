from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional

class UserCreate(BaseModel):
    login: str
    full_name: str
    role: str = "trainee"
    department: Optional[str] = None

class UserResponse(UserCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class AttemptSubmit(BaseModel):
    session_id: int
    question_id: int
    selected_options: List[int] = Field(default_factory=list)  # ✅ FIX [Low]: Правильная инициализация списка
    time_spent_sec: int

class AttemptResponse(BaseModel):
    is_correct: bool
    earned_points: float
    explanation: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class RatingItem(BaseModel):
    user_id: int
    login: str
    full_name: str
    cumulative_score: float
    level: str
    department: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)