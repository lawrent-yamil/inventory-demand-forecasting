from datetime import date

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, get_product_or_404
from app.schemas import SaleCreate, SaleRead
from app.services import inventory

router = APIRouter(prefix="/sales", tags=["sales"])


@router.post("", response_model=SaleRead, status_code=status.HTTP_201_CREATED)
def create_sale(payload: SaleCreate, db: DbSession):
    """Registers a sale and the matching stock movement in one transaction."""
    product = get_product_or_404(db, payload.product_id)
    try:
        sale = inventory.record_sale(
            db,
            product,
            quantity=payload.quantity,
            sold_on=payload.sold_on or date.today(),
            unit_price=payload.unit_price,
        )
    except inventory.InsufficientStockError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    db.commit()
    return sale
