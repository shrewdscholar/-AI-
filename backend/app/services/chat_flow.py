from datetime import datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.constants import validate_product_issue
from app.models.conversation import Conversation, ConversationStatus, Message, MessageRole
from app.models.user import User, UserRole
from app.services import ai_qwen, knowledge, redis_chat
from app.utils.time import beijing_now
from app.ws.manager import manager


def wants_handoff(text: str) -> bool:
    t = text.strip()
    for k in settings.handoff_keywords:
        if k in t:
            return True
    return False


async def handle_customer_message(
    db: Session,
    conv: Conversation,
    user: User,
    content: str,
) -> tuple[Message, Message | None, str | None]:
    validate_product_issue(conv.product_type, conv.issue_type)
    if user.id != conv.customer_id:
        raise PermissionError("无权在此会话发言")
    if conv.status == ConversationStatus.closed:
        raise ValueError("会话已结束")

    user_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.customer,
        content=content.strip(),
        sender_user_id=user.id,
    )
    db.add(user_msg)
    db.flush()

    await manager.send_json_conversation(
        conv.id,
        {
            "type": "message",
            "message": {
                "id": user_msg.id,
                "role": "customer",
                "content": user_msg.content,
                "sender_user_id": user.id,
                "created_at": user_msg.created_at.isoformat(),
            },
        },
    )

    if conv.status in (ConversationStatus.human_chatting, ConversationStatus.waiting_agent):
        db.commit()
        db.refresh(user_msg)
        return user_msg, None, None

    if wants_handoff(content):
        conv.status = ConversationStatus.waiting_agent
        sys_msg = Message(
            conversation_id=conv.id,
            role=MessageRole.system,
            content="用户请求转人工客服，请客服人员尽快接入。智能客服已暂停自动回复。",
            sender_user_id=None,
        )
        db.add(sys_msg)
        db.commit()
        db.refresh(user_msg)
        db.refresh(sys_msg)
        redis_chat.clear_history(conv.id)
        await manager.send_json_conversation(
            conv.id,
            {
                "type": "message",
                "message": {
                    "id": sys_msg.id,
                    "role": "system",
                    "content": sys_msg.content,
                    "sender_user_id": None,
                    "created_at": sys_msg.created_at.isoformat(),
                },
            },
        )
        await manager.broadcast_agents(
            {"type": "transfer_request", "conversation_id": conv.id, "customer_id": conv.customer_id}
        )
        await manager.broadcast_agents({"type": "agent_refresh", "reason": "transfer"})
        return user_msg, None, "已为您转接人工客服，请稍候。"

    hits = knowledge.search_knowledge(db, conv.product_type, conv.issue_type, content)
    snippets = [f"【{h.title}】\n{h.answer}" for h in hits[:5]]
    system = ai_qwen.build_system_prompt(conv.product_type, conv.issue_type, snippets)
    hist = redis_chat.get_history(conv.id)
    api_messages: list[dict[str, str]] = []
    for m in hist:
        r = m.get("role", "user")
        api_messages.append(
            {"role": "user" if r == "user" else "assistant", "content": m.get("content", "")}
        )
    api_messages.append({"role": "user", "content": content.strip()})
    reply_text = ai_qwen.call_qwen(api_messages, system)
    if not reply_text:
        reply_text = "抱歉，我暂时无法回答，请尝试换种描述或输入「转人工」联系客服。"

    ai_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.ai,
        content=reply_text,
        sender_user_id=None,
    )
    db.add(ai_msg)
    redis_chat.append_message(conv.id, "user", content.strip())
    redis_chat.append_message(conv.id, "assistant", reply_text)
    db.commit()
    db.refresh(user_msg)
    db.refresh(ai_msg)

    await manager.send_json_conversation(
        conv.id,
        {
            "type": "message",
            "message": {
                "id": ai_msg.id,
                "role": "ai",
                "content": ai_msg.content,
                "sender_user_id": None,
                "created_at": ai_msg.created_at.isoformat(),
            },
        },
    )

    return user_msg, ai_msg, None


def handle_agent_message(db: Session, conv: Conversation, agent: User, content: str) -> Message:
    if agent.role != UserRole.agent:
        raise PermissionError("仅客服可发送")
    if conv.agent_id != agent.id:
        raise PermissionError("您未接入此会话")
    if conv.status != ConversationStatus.human_chatting:
        raise ValueError("当前非人工接待状态")
    msg = Message(
        conversation_id=conv.id,
        role=MessageRole.agent,
        content=content.strip(),
        sender_user_id=agent.id,
    )
    db.add(msg)
    if conv.first_agent_response_at is None:
        conv.first_agent_response_at = beijing_now()
    db.commit()
    db.refresh(msg)
    return msg


def close_conversation(db: Session, conv: Conversation, user: User) -> None:
    if conv.status == ConversationStatus.closed:
        return

    if user.role == UserRole.customer:
        if conv.customer_id != user.id:
            raise PermissionError("无权结束此会话")
    elif user.role == UserRole.agent:
        is_assigned = conv.agent_id == user.id
        is_waiting_queue = conv.status == ConversationStatus.waiting_agent
        if not (is_assigned or is_waiting_queue):
            raise PermissionError("仅已接入的客服可结束会话，或结束「待接入」队列中的会话")
    elif user.role == UserRole.admin:
        pass
    else:
        raise PermissionError("无权结束会话")

    conv.status = ConversationStatus.closed
    conv.closed_at = beijing_now()
    try:
        redis_chat.clear_history(conv.id)
    except Exception:
        pass
    db.commit()


def reopen_conversation(db: Session, conv: Conversation, user: User) -> Message:
    from app.models.rating import Rating

    if user.role != UserRole.customer or conv.customer_id != user.id:
        raise PermissionError("无权操作")
    if conv.status != ConversationStatus.closed:
        raise ValueError("仅已结束的会话可再次发起对话")

    conv.status = ConversationStatus.ai_chatting
    conv.agent_id = None
    conv.closed_at = None
    conv.first_agent_response_at = None
    db.query(Rating).filter(Rating.conversation_id == conv.id).delete(synchronize_session=False)

    sys_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.system,
        content="您已在本会话重新发起咨询，智能客服继续为您服务；需要人工请发送「转人工」。",
        sender_user_id=None,
    )
    db.add(sys_msg)
    try:
        redis_chat.clear_history(conv.id)
    except Exception:
        pass
    db.commit()
    db.refresh(sys_msg)
    return sys_msg
