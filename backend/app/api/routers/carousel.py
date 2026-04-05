import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.database import get_db
from app.models.carousel import CarouselImage
from app.models.user import User, UserRole
from app.schemas.carousel import CarouselImageOut, CarouselReorderItem

router = APIRouter(tags=["carousel"])

# backend/app/api/routers/this_file.py -> parents[3] == backend 项目根
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "static" / "uploads"
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _ensure_upload_dir() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _to_out(row: CarouselImage) -> CarouselImageOut:
    return CarouselImageOut(
        id=row.id,
        url=row.path,
        sort_order=row.sort_order,
        enabled=row.enabled,
        created_at=row.created_at,
    )


@router.get("/carousel", response_model=list[CarouselImageOut])
def list_carousel_public(db: Session = Depends(get_db)):
    rows = (
        db.query(CarouselImage)
        .filter(CarouselImage.enabled.is_(True))
        .order_by(CarouselImage.sort_order.asc(), CarouselImage.id.asc())
        .all()
    )
    return [_to_out(r) for r in rows]


@router.get("/admin/carousel", response_model=list[CarouselImageOut])
def admin_list_carousel(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.admin)),
):
    rows = db.query(CarouselImage).order_by(CarouselImage.sort_order.asc(), CarouselImage.id.asc()).all()
    return [_to_out(r) for r in rows]


@router.post("/admin/carousel/upload", response_model=CarouselImageOut)
async def admin_upload_carousel(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.admin)),
    file: UploadFile = File(...),
):
    _ensure_upload_dir()
    if not file.filename:
        raise HTTPException(400, detail="无效文件")
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, detail="仅支持 jpg/png/webp/gif")
    name = f"{uuid.uuid4().hex}{ext}"
    dest = UPLOAD_DIR / name
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, detail="单张不超过 5MB")
    dest.write_bytes(content)
    path = f"/uploads/{name}"
    mx = db.query(func.max(CarouselImage.sort_order)).scalar()
    sort_order = (mx or 0) + 1
    row = CarouselImage(path=path, sort_order=sort_order, enabled=True)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_out(row)


@router.delete("/admin/carousel/{image_id}")
def admin_delete_carousel(
    image_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.admin)),
):
    row = db.query(CarouselImage).filter(CarouselImage.id == image_id).first()
    if not row:
        raise HTTPException(404, detail="不存在")
    fname = Path(row.path).name
    fp = UPLOAD_DIR / fname
    if fp.is_file():
        try:
            fp.unlink()
        except OSError:
            pass
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.patch("/admin/carousel/reorder")
def admin_reorder_carousel(
    body: list[CarouselReorderItem],
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.admin)),
):
    for item in body:
        row = db.query(CarouselImage).filter(CarouselImage.id == item.id).first()
        if row:
            row.sort_order = item.sort_order
    db.commit()
    return {"ok": True}


@router.patch("/admin/carousel/{image_id}/toggle")
def admin_toggle_carousel(
    image_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.admin)),
):
    row = db.query(CarouselImage).filter(CarouselImage.id == image_id).first()
    if not row:
        raise HTTPException(404, detail="不存在")
    row.enabled = not row.enabled
    db.commit()
    return _to_out(row)
