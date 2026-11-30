from datetime import date

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, get_product_or_404
from app.models import MovementType
from app.schemas import MovementCreate, MovementRead
from app.services import inventory

router = APIRouter(prefix="/movements", tags=["movements"])


@router.post("", response_model=MovementRead, status_code=status.HTTP_201_CREATED)
def create_movement(payload: MovementCreate, db: DbSession):
    """Registers a purchase received from a supplier or a manual stock adjustment."""
    product = get_product_or_404(db, payload.product_id)
    try:
        movement = inventory.record_movement(
            db,
            product,
            movement_type=MovementType(payload.movement_type),
            quantity=payload.quantity,
            occurred_on=payload.occurred_on or date.today(),
            note=payload.note,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None
    except inventory.InsufficientStockError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    db.commit()
    return movement
