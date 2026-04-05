import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.utils.time import beijing_now


class ConversationStatus(str, enum.Enum):
    ai_chatting = "ai_chatting"
    waiting_agent = "waiting_agent"
    human_chatting = "human_chatting"
    closed = "closed"


class MessageRole(str, enum.Enum):
    customer = "customer"
    ai = "ai"
    agent = "agent"
    system = "system"


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    product_type: Mapped[str] = mapped_column(String(32))
    issue_type: Mapped[str] = mapped_column(String(32))
    status: Mapped[ConversationStatus] = mapped_column(
        Enum(
            ConversationStatus,
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
            length=32,
        ),
        default=ConversationStatus.ai_chatting,
    )
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=beijing_now)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    first_agent_response_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    customer = relationship("User", foreign_keys=[customer_id], back_populates="conversations_as_customer")
    agent = relationship("User", foreign_keys=[agent_id], back_populates="conversations_as_agent")
    messages = relationship("Message", back_populates="conversation", order_by="Message.created_at")
    rating = relationship("Rating", back_populates="conversation", uselist=False)


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    role: Mapped[MessageRole] = mapped_column(
        Enum(MessageRole, values_callable=lambda x: [e.value for e in x], native_enum=False, length=32)
    )
    content: Mapped[str] = mapped_column(Text)
    sender_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=beijing_now)

    conversation = relationship("Conversation", back_populates="messages")
