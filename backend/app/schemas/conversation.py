from datetime import datetime

from pydantic import BaseModel, Field

from app.models.conversation import ConversationStatus, MessageRole


class ConversationCreate(BaseModel):
    product_type: str = Field(..., description="smartwatch|laptop|smartphone|earphone|tablet")
    issue_type: str = Field(
        ..., description="warranty|repair|fault_qa|tutorial|other|hardware"
    )


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    role: MessageRole
    content: str
    sender_user_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationOut(BaseModel):
    id: int
    customer_id: int
    agent_id: int | None
    product_type: str
    issue_type: str
    status: ConversationStatus
    summary: str | None
    created_at: datetime
    closed_at: datetime | None
    messages: list[MessageOut] = []

    model_config = {"from_attributes": True}


class UserPartyOut(BaseModel):
    id: int
    username: str
    full_name: str | None
    phone: str | None
    role: str
    agent_display_name: str | None = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_user(cls, u) -> "UserPartyOut":
        return cls(
            id=u.id,
            username=u.username,
            full_name=u.full_name,
            phone=u.phone,
            role=u.role.value,
            agent_display_name=getattr(u, "agent_display_name", None),
        )


class ConversationWorkspaceOut(ConversationOut):
    """客服/管理端：含用户、客服信息与会话概览（summary）"""

    customer: UserPartyOut
    agent_user: UserPartyOut | None = None


class ConversationSummaryUpdate(BaseModel):
    summary: str = Field(..., min_length=0, max_length=4000)


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=8000)


class ChatSendResult(BaseModel):
    message: MessageOut
    ai_reply: MessageOut | None = None
    transferred_to_human: bool = False
    system_notice: str | None = None
