from pydantic import BaseModel, field_validator
from enum import Enum
from typing import Optional

class User(BaseModel):
    user_id: int
    username: str
    projects: list[int]

class Priority(Enum):
    low = 'Низкий'
    medium = 'Средний'
    high = 'Высокий'
    critical = 'Чрезвычайный'

class Stage(Enum):
    open = 'Открыта'
    in_progress = 'В работе'
    resolved = 'Решена'
    closed = 'Закрыта'

class Issue(BaseModel):
    id: int
    description: str
    priority: Priority
    project_id: int
    stage: Stage
    author_id: int
    assignee_id: int | None = None

class IssueCreate(BaseModel):
    description: str
    priority: Priority
    project_id: int
    author_id: int

class IssuePatch(BaseModel):
    stage: Optional[Stage] = None
    assignee_id: Optional[int] = None

    @field_validator("stage")
    @classmethod
    def stage_not_none(cls, value):
        if value is None:
            raise ValueError("stage cannot be null")
        else:
            return value