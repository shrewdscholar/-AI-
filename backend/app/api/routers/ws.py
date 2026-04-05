from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.database import SessionLocal
from app.models.user import User, UserRole
from app.ws.manager import manager

router = APIRouter()


def _user_from_token(token: str) -> User | None:
    payload = decode_token(token)
    if not payload or "sub" not in payload:
        return None
    db = SessionLocal()
    try:
        return db.query(User).filter(User.username == payload["sub"]).first()
    finally:
        db.close()


@router.websocket("/ws/conversation/{conversation_id}")
async def ws_conversation(
    websocket: WebSocket,
    conversation_id: int,
    token: str = Query(...),
):
    user = _user_from_token(token)
    if not user:
        await websocket.close(code=4401)
        return
    db = SessionLocal()
    try:
        from app.models.conversation import Conversation, ConversationStatus

        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conv:
            await websocket.close(code=4404)
            return
        if user.role == UserRole.admin:
            pass
        elif user.role == UserRole.customer and conv.customer_id != user.id:
            await websocket.close(code=4403)
            return
        elif user.role == UserRole.agent:
            if conv.status == ConversationStatus.waiting_agent:
                pass
            elif conv.agent_id == user.id:
                pass
            else:
                await websocket.close(code=4403)
                return
    finally:
        db.close()

    await manager.connect_conversation(conversation_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_conversation(conversation_id, websocket)


@router.websocket("/ws/agent/events")
async def ws_agent_events(websocket: WebSocket, token: str = Query(...)):
    user = _user_from_token(token)
    if not user or user.role != UserRole.agent:
        await websocket.close(code=4403)
        return
    await manager.connect_agent_broadcast(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_agent(websocket)
