from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from decimal import Decimal
from datetime import datetime
from database import get_db
import models, schemas
from auth import get_current_user, require_manager_or_admin

router = APIRouter(prefix="/api/returns", tags=["returns"])


def _next_return_number(db: Session) -> str:
    count = db.query(models.Return).count()
    return f"RET-{datetime.now().year}-{count + 1:04d}"


@router.get("", response_model=list[schemas.ReturnOut])
def list_returns(
    status: Optional[models.ReturnStatus] = Query(None),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(models.Return)
    if status:
        q = q.filter(models.Return.status == status)
    return q.order_by(models.Return.created_at.desc()).all()


@router.get("/{return_id}", response_model=schemas.ReturnOut)
def get_return(return_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    r = db.query(models.Return).filter(models.Return.id == return_id).first()
    if not r:
        raise HTTPException(404, "Return not found")
    return r


@router.post("", response_model=schemas.ReturnOut)
def create_return(
    ret_in: schemas.ReturnCreate,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    sale = db.query(models.Sale).filter(models.Sale.id == ret_in.sale_id).first()
    if not sale:
        raise HTTPException(404, "Sale not found")

    # Validate items are part of this sale
    sale_book_qty = {si.book_id: si.quantity for si in sale.items}
    ret = models.Return(
        return_number=_next_return_number(db),
        sale_id=ret_in.sale_id,
        customer_id=sale.customer_id,
        reason=ret_in.reason,
        notes=ret_in.notes,
    )
    db.add(ret)
    db.flush()

    refund_total = Decimal("0")
    for item in ret_in.items:
        if item.book_id not in sale_book_qty:
            raise HTTPException(400, f"Book {item.book_id} not in original sale")
        if item.quantity > sale_book_qty[item.book_id]:
            raise HTTPException(400, f"Return quantity exceeds sold quantity for book {item.book_id}")

        book = db.query(models.Book).filter(models.Book.id == item.book_id).first()
        sale_item = next(si for si in sale.items if si.book_id == item.book_id)
        refund = sale_item.unit_price * item.quantity
        refund_total += refund

        db.add(models.ReturnItem(
            return_id=ret.id,
            book_id=item.book_id,
            quantity=item.quantity,
            refund_amount=refund,
        ))

    ret.refund_amount = refund_total
    db.commit()
    db.refresh(ret)
    return ret


@router.post("/{return_id}/process", response_model=schemas.ReturnOut)
def process_return(
    return_id: int,
    decision: schemas.ReturnDecision,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_manager_or_admin),
):
    ret = db.query(models.Return).filter(models.Return.id == return_id).first()
    if not ret:
        raise HTTPException(404, "Return not found")
    if ret.status != models.ReturnStatus.pending:
        raise HTTPException(400, "Return already processed")

    ret.status = decision.status
    ret.processed_by = current_user.id
    ret.processed_at = datetime.utcnow()
    if decision.notes:
        ret.notes = (ret.notes or "") + f"\n[Decision] {decision.notes}"

    if decision.status == models.ReturnStatus.approved:
        ret.refund_method = decision.refund_method
        # Restore stock
        for item in ret.items:
            book = db.query(models.Book).filter(models.Book.id == item.book_id).first()
            if book:
                book.stock_quantity += item.quantity
        # Update sale status
        sale = db.query(models.Sale).filter(models.Sale.id == ret.sale_id).first()
        if sale:
            sale.status = models.SaleStatus.refunded

    db.commit()
    db.refresh(ret)
    return ret
