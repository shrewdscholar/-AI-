from fastapi import APIRouter

from app.constants import ISSUE_LABELS, PRODUCT_LABELS

router = APIRouter(prefix="/meta", tags=["meta"])


@router.get("/enums")
def enums():
    return {
        "products": [{"value": k, "label": v} for k, v in PRODUCT_LABELS.items()],
        "issues": [{"value": k, "label": v} for k, v in ISSUE_LABELS.items()],
    }
