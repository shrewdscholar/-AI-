from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole


class UserAdminUpdate(BaseModel):
    email: str | None = None
    full_name: str | None = None
    phone: str | None = None
    is_active: bool | None = None
    role: UserRole | None = None


class AgentCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr | None = None
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str | None = None
    phone: str | None = None
    agent_display_name: str | None = None
    agent_bio: str | None = None
