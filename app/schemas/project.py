from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None


class ProjectAssignUsers(BaseModel):
    user_ids: List[int]


class UserInProject(BaseModel):
    id: int
    name: str
    email: str

    class Config:
        from_attributes = True


class ProjectResponse(ProjectBase):
    id: int
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    assigned_users: List[UserInProject] = []

    class Config:
        from_attributes = True