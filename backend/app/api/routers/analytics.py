from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.database import get_db
from app.models.conversation import Conversation, ConversationStatus
from app.models.rating import Rating
from app.models.user import User, UserRole
from app.utils.time import beijing_now

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard")
def dashboard(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.admin))],
) -> dict[str, Any]:
    total_users = db.query(func.count(User.id)).filter(User.role == UserRole.customer).scalar() or 0
    total_agents = db.query(func.count(User.id)).filter(User.role == UserRole.agent).scalar() or 0
    total_conv = db.query(func.count(Conversation.id)).scalar() or 0
    closed = (
        db.query(func.count(Conversation.id))
        .filter(Conversation.status == ConversationStatus.closed)
        .scalar()
        or 0
    )
    avg_score = db.query(func.avg(Rating.score)).scalar()
    by_product = (
        db.query(Conversation.product_type, func.count(Conversation.id))
        .group_by(Conversation.product_type)
        .all()
    )
    by_issue = (
        db.query(Conversation.issue_type, func.count(Conversation.id))
        .group_by(Conversation.issue_type)
        .all()
    )
    since = beijing_now() - timedelta(days=14)
    daily = (
        db.query(func.date(Conversation.created_at).label("d"), func.count(Conversation.id))
        .filter(Conversation.created_at >= since)
        .group_by(func.date(Conversation.created_at))
        .all()
    )
    return {
        "summary": {
            "customers": int(total_users),
            "agents": int(total_agents),
            "conversations": int(total_conv),
            "closed_conversations": int(closed),
            "avg_rating": round(float(avg_score), 2) if avg_score is not None else None,
        },
        "product_distribution": [{"name": p, "value": int(n)} for p, n in by_product],
        "issue_distribution": [{"name": i, "value": int(n)} for i, n in by_issue],
        "conversations_per_day": [{"date": str(d), "count": int(n)} for d, n in daily],
    }


@router.get("/response-stats")
def response_stats(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.admin))],
) -> dict[str, Any]:
    """客服首次响应耗时样本：已关闭且有人工接入的会话。"""
    rows = (
        db.query(Conversation)
        .filter(
            Conversation.status == ConversationStatus.closed,
            Conversation.first_agent_response_at.isnot(None),
        )
        .all()
    )
    buckets = {"0-1分钟": 0, "1-5分钟": 0, "5-15分钟": 0, "15分钟以上": 0}
    for c in rows:
        delta = (c.first_agent_response_at - c.created_at).total_seconds() / 60.0
        if delta <= 1:
            buckets["0-1分钟"] += 1
        elif delta <= 5:
            buckets["1-5分钟"] += 1
        elif delta <= 15:
            buckets["5-15分钟"] += 1
        else:
            buckets["15分钟以上"] += 1
    return {
        "first_response_buckets": [{"name": k, "value": v} for k, v in buckets.items()],
        "sample_size": len(rows),
    }
