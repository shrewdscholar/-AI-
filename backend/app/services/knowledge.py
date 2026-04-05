from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeEntry


def search_knowledge(
    db: Session,
    product_type: str,
    issue_type: str,
    user_text: str,
    limit: int = 5,
) -> list[KnowledgeEntry]:
    text = user_text.strip().lower()
    q = db.query(KnowledgeEntry).filter(
        (KnowledgeEntry.product_type.is_(None)) | (KnowledgeEntry.product_type == product_type)
    )
    q = q.filter((KnowledgeEntry.issue_type.is_(None)) | (KnowledgeEntry.issue_type == issue_type))
    rows = q.order_by(KnowledgeEntry.priority.desc(), KnowledgeEntry.id).all()
    scored: list[tuple[int, KnowledgeEntry]] = []
    for row in rows:
        score = 0
        if row.keywords:
            for kw in row.keywords.replace("，", ",").split(","):
                k = kw.strip().lower()
                if k and k in text:
                    score += 2
        if row.title and row.title.lower() in text:
            score += 3
        if score > 0:
            scored.append((score, row))
    scored.sort(key=lambda x: (-x[0], -x[1].priority))
    if scored:
        return [x[1] for x in scored[:limit]]
    return rows[:limit]
