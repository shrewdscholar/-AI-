from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.core.security import get_password_hash
from app.database import get_db
from app.models.conversation import Conversation, ConversationStatus
from app.models.rating import Rating
from app.models.user import User, UserRole
from app.schemas.admin import AgentCreate, UserAdminUpdate
from app.schemas.auth import UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.admin))],
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    role: UserRole | None = None,
):
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    return q.order_by(User.id.desc()).offset(skip).limit(limit).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserAdminUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.admin))],
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, detail="用户不存在")
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(u, k, v)
    db.commit()
    db.refresh(u)
    return u


@router.post("/agents", response_model=UserOut)
def create_agent(
    body: AgentCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.admin))],
):
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(400, detail="用户名已存在")
    if body.email and db.query(User).filter(User.email == body.email).first():
        raise HTTPException(400, detail="邮箱已被使用")
    if body.phone and db.query(User).filter(User.phone == body.phone).first():
        raise HTTPException(400, detail="联系电话已被使用")
    u = User(
        username=body.username,
        email=body.email,
        hashed_password=get_password_hash(body.password),
        role=UserRole.agent,
        full_name=body.full_name,
        phone=body.phone,
        agent_display_name=body.agent_display_name or body.full_name or body.username,
        agent_bio=body.agent_bio,
        agent_online=False,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@router.get("/conversations", response_model=list[dict])
def list_all_conversations(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.admin))],
    skip: int = 0,
    limit: int = 100,
):
    rows = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .order_by(Conversation.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    out = []
    for c in rows:
        out.append(
            {
                "id": c.id,
                "customer_id": c.customer_id,
                "agent_id": c.agent_id,
                "product_type": c.product_type,
                "issue_type": c.issue_type,
                "status": c.status.value,
                "summary": c.summary,
                "created_at": c.created_at.isoformat(),
                "closed_at": c.closed_at.isoformat() if c.closed_at else None,
                "message_count": len(c.messages),
            }
        )
    return out


@router.get("/ratings", response_model=list[dict])
def list_ratings(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.admin))],
    skip: int = 0,
    limit: int = 200,
):
    rows = db.query(Rating).order_by(Rating.created_at.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id": r.id,
            "conversation_id": r.conversation_id,
            "user_id": r.user_id,
            "score": r.score,
            "comment": r.comment,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
