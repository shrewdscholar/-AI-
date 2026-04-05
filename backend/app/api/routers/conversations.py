from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_roles
from app.constants import validate_product_issue
from app.database import get_db
from app.models.conversation import Conversation, ConversationStatus, Message, MessageRole
from app.models.user import User, UserRole
from app.schemas.auth import UserOut
from app.schemas.conversation import (
    ChatSendResult,
    ConversationCreate,
    ConversationOut,
    ConversationSummaryUpdate,
    ConversationWorkspaceOut,
    MessageCreate,
    MessageOut,
    UserPartyOut,
)
from app.schemas.rating import RatingCreate, RatingOut
from app.models.rating import Rating
from app.services import chat_flow
from app.ws.manager import manager

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _to_msg_out(m: Message) -> MessageOut:
    return MessageOut.model_validate(m)


def _build_workspace(db: Session, conv: Conversation) -> ConversationWorkspaceOut:
    cust = db.query(User).filter(User.id == conv.customer_id).first()
    if not cust:
        raise HTTPException(500, detail="客户数据异常")
    ag = db.query(User).filter(User.id == conv.agent_id).first() if conv.agent_id else None
    base = ConversationOut.model_validate(conv)
    return ConversationWorkspaceOut(
        **base.model_dump(),
        customer=UserPartyOut.from_user(cust),
        agent_user=UserPartyOut.from_user(ag) if ag else None,
    )


@router.post("", response_model=ConversationOut)
async def create_conversation(
    body: ConversationCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles(UserRole.customer))],
):
    try:
        validate_product_issue(body.product_type, body.issue_type)
    except ValueError as e:
        raise HTTPException(400, str(e))
    conv = Conversation(
        customer_id=user.id,
        product_type=body.product_type,
        issue_type=body.issue_type,
        status=ConversationStatus.ai_chatting,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    await manager.broadcast_agents({"type": "agent_refresh", "reason": "new_conversation"})
    return ConversationOut.model_validate(conv)


@router.get("/me", response_model=list[ConversationOut])
def list_my_conversations(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    q = db.query(Conversation).options(joinedload(Conversation.messages))
    if user.role == UserRole.customer:
        q = q.filter(Conversation.customer_id == user.id)
    elif user.role == UserRole.agent:
        q = q.filter(
            (Conversation.agent_id == user.id) | (Conversation.status == ConversationStatus.waiting_agent)
        )
    else:
        q = q
    rows = q.order_by(Conversation.created_at.desc()).limit(200).all()
    return [ConversationOut.model_validate(c) for c in rows]


@router.get("/waiting", response_model=list[ConversationOut])
def list_waiting(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles(UserRole.agent, UserRole.admin))],
):
    rows = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.status == ConversationStatus.waiting_agent)
        .order_by(Conversation.created_at.asc())
        .all()
    )
    return [ConversationOut.model_validate(c) for c in rows]


@router.get("/agents", response_model=list[UserOut])
def list_agents(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    if user.role not in (UserRole.customer, UserRole.admin):
        raise HTTPException(403, detail="仅客户或管理员可查看客服列表")
    agents = (
        db.query(User)
        .filter(User.role == UserRole.agent, User.is_active.is_(True))
        .order_by(User.agent_online.desc(), User.id)
        .all()
    )
    return agents


@router.get("/{conv_id}/workspace", response_model=ConversationWorkspaceOut)
def get_conversation_workspace(
    conv_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    if user.role not in (UserRole.agent, UserRole.admin):
        raise HTTPException(403, detail="仅客服或管理员可查看会话工作台")
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conv_id)
        .first()
    )
    if not conv:
        raise HTTPException(404, detail="会话不存在")
    if user.role == UserRole.agent:
        if conv.status == ConversationStatus.waiting_agent:
            pass
        elif conv.agent_id == user.id:
            pass
        else:
            raise HTTPException(403, detail="无权查看")
    return _build_workspace(db, conv)


@router.patch("/{conv_id}/summary", response_model=ConversationWorkspaceOut)
def update_conversation_summary(
    conv_id: int,
    body: ConversationSummaryUpdate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conv_id)
        .first()
    )
    if not conv:
        raise HTTPException(404, detail="会话不存在")
    if user.role == UserRole.admin:
        pass
    elif user.role == UserRole.agent:
        if conv.agent_id != user.id or conv.status != ConversationStatus.human_chatting:
            raise HTTPException(403, detail="仅当前接入客服在人工接待中可编辑会话概览")
    else:
        raise HTTPException(403, detail="无权编辑概览")
    conv.summary = body.summary.strip() if body.summary else None
    db.commit()
    db.refresh(conv)
    return _build_workspace(db, conv)


@router.post("/{conv_id}/reopen")
async def reopen_conversation_route(
    conv_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles(UserRole.customer))],
):
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv or conv.customer_id != user.id:
        raise HTTPException(404, detail="会话不存在")
    try:
        sys_msg = chat_flow.reopen_conversation(db, conv, user)
    except PermissionError as e:
        raise HTTPException(403, detail=str(e))
    except ValueError as e:
        raise HTTPException(400, detail=str(e))
    db.refresh(conv)
    await manager.send_json_conversation(
        conv.id,
        {
            "type": "reopened",
            "message": {
                "id": sys_msg.id,
                "role": "system",
                "content": sys_msg.content,
                "sender_user_id": None,
                "created_at": sys_msg.created_at.isoformat(),
            },
        },
    )
    await manager.broadcast_agents({"type": "agent_refresh", "reason": "reopen"})
    return {"ok": True}


@router.get("/{conv_id}", response_model=ConversationOut)
def get_conversation(
    conv_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conv_id)
        .first()
    )
    if not conv:
        raise HTTPException(404, detail="会话不存在")
    if user.role == UserRole.admin:
        return ConversationOut.model_validate(conv)
    if user.role == UserRole.customer and conv.customer_id != user.id:
        raise HTTPException(403, detail="无权查看")
    if user.role == UserRole.agent:
        if conv.status == ConversationStatus.waiting_agent:
            pass
        elif conv.agent_id == user.id:
            pass
        else:
            raise HTTPException(403, detail="无权查看")
    return ConversationOut.model_validate(conv)


@router.post("/{conv_id}/messages", response_model=ChatSendResult)
async def send_message(
    conv_id: int,
    body: MessageCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(404, detail="会话不存在")
    if user.role == UserRole.customer:
        try:
            u_msg, ai_msg, notice = await chat_flow.handle_customer_message(db, conv, user, body.content)
        except PermissionError as e:
            raise HTTPException(403, detail=str(e))
        except ValueError as e:
            raise HTTPException(400, detail=str(e))
        return ChatSendResult(
            message=_to_msg_out(u_msg),
            ai_reply=_to_msg_out(ai_msg) if ai_msg else None,
            transferred_to_human=notice is not None,
            system_notice=notice,
        )
    if user.role == UserRole.agent:
        try:
            m = chat_flow.handle_agent_message(db, conv, user, body.content)
        except PermissionError as e:
            raise HTTPException(403, detail=str(e))
        except ValueError as e:
            raise HTTPException(400, detail=str(e))
        await manager.send_json_conversation(
            conv.id,
            {
                "type": "message",
                "message": {
                    "id": m.id,
                    "role": "agent",
                    "content": m.content,
                    "sender_user_id": user.id,
                    "created_at": m.created_at.isoformat(),
                },
            },
        )
        return ChatSendResult(message=_to_msg_out(m))
    raise HTTPException(403, detail="无权发送消息")


@router.post("/{conv_id}/claim", response_model=ConversationOut)
async def claim_conversation(
    conv_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles(UserRole.agent))],
):
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conv_id)
        .first()
    )
    if not conv:
        raise HTTPException(404, detail="会话不存在")
    if conv.status != ConversationStatus.waiting_agent:
        raise HTTPException(400, detail="当前会话不在待接入队列")
    conv.agent_id = user.id
    conv.status = ConversationStatus.human_chatting
    user.agent_online = True
    sys_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.system,
        content=f"客服 {user.agent_display_name or user.username} 已接入，为您提供服务。",
        sender_user_id=None,
    )
    db.add(sys_msg)
    db.commit()
    db.refresh(conv)
    await manager.send_json_conversation(
        conv.id,
        {
            "type": "claimed",
            "agent_id": user.id,
            "message": {
                "id": sys_msg.id,
                "role": "system",
                "content": sys_msg.content,
                "created_at": sys_msg.created_at.isoformat(),
            },
        },
    )
    await manager.broadcast_agents({"type": "agent_refresh", "reason": "claimed"})
    return ConversationOut.model_validate(conv)


@router.post("/{conv_id}/close")
async def close_conversation(
    conv_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(404, detail="会话不存在")
    try:
        chat_flow.close_conversation(db, conv, user)
    except PermissionError as e:
        raise HTTPException(403, detail=str(e))
    await manager.send_json_conversation(conv.id, {"type": "closed", "conversation_id": conv.id})
    await manager.broadcast_agents({"type": "agent_refresh", "reason": "closed"})
    return {"ok": True}


@router.post("/{conv_id}/rating", response_model=RatingOut)
def submit_rating(
    conv_id: int,
    body: RatingCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles(UserRole.customer))],
):
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv or conv.customer_id != user.id:
        raise HTTPException(404, detail="会话不存在")
    if conv.status != ConversationStatus.closed:
        raise HTTPException(400, detail="请先结束会话后再评价")
    if db.query(Rating).filter(Rating.conversation_id == conv_id).first():
        raise HTTPException(400, detail="已评价过")
    r = Rating(conversation_id=conv_id, user_id=user.id, score=body.score, comment=body.comment)
    db.add(r)
    db.commit()
    db.refresh(r)
    return r
