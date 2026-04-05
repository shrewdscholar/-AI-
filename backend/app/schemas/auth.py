import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import UserRole


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    phone: str = Field(..., min_length=8, max_length=32, description="联系电话")
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = UserRole.customer
    full_name: str | None = None
    email: EmailStr | None = None

    @field_validator("phone")
    @classmethod
    def phone_ok(cls, v: str) -> str:
        s = re.sub(r"[\s\-]+", "", v.strip())
        if not re.match(r"^\+?\d{8,15}$", s):
            raise ValueError("请输入有效的联系电话（数字 8–15 位）")
        return s


class UserLogin(BaseModel):
    username: str
    password: str
    role: UserRole = UserRole.customer


class UserOut(BaseModel):
    id: int
    username: str
    email: str | None
    role: UserRole
    full_name: str | None
    phone: str | None
    is_active: bool = True
    agent_display_name: str | None
    agent_bio: str | None
    agent_online: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str
    role: str
