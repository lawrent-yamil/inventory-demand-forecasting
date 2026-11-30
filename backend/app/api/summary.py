from datetime import date

from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas import Summary
from app.services import inventory

router = APIRouter(prefix="/summary", tags=["summary"])


@router.get("", response_model=Summary)
def get_summary(db: DbSession):
    """Headline numbers for the dashboard."""
    return inventory.summary(db, today=date.today())
