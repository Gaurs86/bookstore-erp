from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from decimal import Decimal
from database import get_db
import models, schemas
from auth import get_current_user, require_manager_or_admin

router = APIRouter(prefix="/api/vendors", tags=["vendors"])


# ── Vendor CRUD ───────────────────────────────────────────────────────────────

@router.get("", response_model=list[schemas.VendorOut])
def list_vendors(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(models.Vendor).filter(models.Vendor.is_active == True).all()


@router.post("", response_model=schemas.VendorOut)
def create_vendor(v_in: schemas.VendorCreate, db: Session = Depends(get_db), _=Depends(require_manager_or_admin)):
    v = models.Vendor(**v_in.model_dump())
    db.add(v)
    db.commit()
    db.refresh(v)
    return v


@router.put("/{vendor_id}", response_model=schemas.VendorOut)
def update_vendor(vendor_id: int, update: schemas.VendorUpdate, db: Session = Depends(get_db), _=Depends(require_manager_or_admin)):
    v = db.query(models.Vendor).filter(models.Vendor.id == vendor_id).first()
    if not v:
        raise HTTPException(404, "Vendor not found")
    for field, val in update.model_dump(exclude_none=True).items():
        setattr(v, field, val)
    db.commit()
    db.refresh(v)
    return v


# ── Purchase Orders ───────────────────────────────────────────────────────────

po_router = APIRouter(prefix="/api/purchase-orders", tags=["purchase-orders"])


def _next_po_number(db: Session) -> str:
    count = db.query(models.PurchaseOrder).count()
    return f"PO-{datetime.now().year}-{count + 1:04d}"


@po_router.get("", response_model=list[schemas.POOut])
def list_pos(
    status: Optional[models.POStatus] = Query(None),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(models.PurchaseOrder)
    if status:
        q = q.filter(models.PurchaseOrder.status == status)
    return q.order_by(models.PurchaseOrder.created_at.desc()).all()


@po_router.get("/{po_id}", response_model=schemas.POOut)
def get_po(po_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(404, "Purchase order not found")
    return po


@po_router.post("", response_model=schemas.POOut)
def create_po(
    po_in: schemas.POCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    total = Decimal("0")
    po = models.PurchaseOrder(
        po_number=_next_po_number(db),
        vendor_id=po_in.vendor_id,
        created_by=current_user.id,
        notes=po_in.notes,
        expected_delivery=po_in.expected_delivery,
    )
    db.add(po)
    db.flush()

    for item in po_in.items:
        book = db.query(models.Book).filter(models.Book.id == item.book_id).first()
        if not book:
            raise HTTPException(404, f"Book {item.book_id} not found")
        subtotal = item.unit_cost * item.quantity
        total += subtotal
        db.add(models.PurchaseOrderItem(
            purchase_order_id=po.id,
            book_id=item.book_id,
            quantity=item.quantity,
            unit_cost=item.unit_cost,
            subtotal=subtotal,
        ))

    po.total_amount = total
    db.commit()
    db.refresh(po)
    return po


@po_router.post("/{po_id}/submit")
def submit_po(po_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po or po.status != models.POStatus.draft:
        raise HTTPException(400, "PO must be in draft to submit")
    po.status = models.POStatus.pending
    db.commit()
    return {"message": "PO submitted for approval"}


@po_router.post("/{po_id}/approve")
def approve_po(
    po_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_manager_or_admin),
):
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po or po.status != models.POStatus.pending:
        raise HTTPException(400, "PO must be pending to approve")
    po.status = models.POStatus.approved
    po.approved_by = current_user.id
    db.commit()
    return {"message": "PO approved"}


@po_router.post("/{po_id}/receive")
def receive_po(
    po_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_manager_or_admin),
):
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po or po.status != models.POStatus.approved:
        raise HTTPException(400, "PO must be approved to receive")

    for item in po.items:
        book = db.query(models.Book).filter(models.Book.id == item.book_id).first()
        if book:
            book.stock_quantity += item.quantity
            book.cost_price = item.unit_cost
            item.received_quantity = item.quantity

    po.status = models.POStatus.received
    db.commit()
    return {"message": "PO received — stock updated"}


@po_router.post("/{po_id}/cancel")
def cancel_po(po_id: int, db: Session = Depends(get_db), _=Depends(require_manager_or_admin)):
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po or po.status in (models.POStatus.received, models.POStatus.cancelled):
        raise HTTPException(400, "Cannot cancel this PO")
    po.status = models.POStatus.cancelled
    db.commit()
    return {"message": "PO cancelled"}
