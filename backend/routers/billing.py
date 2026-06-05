from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from decimal import Decimal
from datetime import datetime
from database import get_db
import models, schemas
from auth import get_current_user

router = APIRouter(prefix="/api/sales", tags=["sales"])

TAX_RATE = Decimal("0.05")  # 5% GST
LOYALTY_RATE = 1  # 1 point per unit of currency spent


def _next_invoice(db: Session) -> str:
    count = db.query(models.Sale).count()
    return f"INV-{datetime.now().year}-{count + 1:05d}"


@router.get("", response_model=list[schemas.SaleOut])
def list_sales(
    customer_id: Optional[int] = Query(None),
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(models.Sale)
    if customer_id:
        q = q.filter(models.Sale.customer_id == customer_id)
    return q.order_by(models.Sale.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{sale_id}", response_model=schemas.SaleOut)
def get_sale(sale_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    sale = db.query(models.Sale).filter(models.Sale.id == sale_id).first()
    if not sale:
        raise HTTPException(404, "Sale not found")
    return sale


@router.post("", response_model=schemas.SaleOut)
def create_sale(
    sale_in: schemas.SaleCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    subtotal = Decimal("0")
    sale_items = []

    for item in sale_in.items:
        book = db.query(models.Book).filter(models.Book.id == item.book_id, models.Book.is_active == True).first()
        if not book:
            raise HTTPException(404, f"Book {item.book_id} not found")
        if book.stock_quantity < item.quantity:
            raise HTTPException(400, f"Insufficient stock for '{book.title}'. Available: {book.stock_quantity}")

        discount = Decimal(str(item.discount_pct)) / Decimal("100")
        unit_price = book.selling_price * (1 - discount)
        item_subtotal = unit_price * item.quantity
        subtotal += item_subtotal

        sale_items.append({
            "book": book,
            "quantity": item.quantity,
            "unit_price": unit_price,
            "discount_pct": item.discount_pct,
            "subtotal": item_subtotal,
        })

    # Loyalty points redemption (1 point = 1 currency unit discount)
    loyalty_discount = Decimal(str(sale_in.loyalty_points_redeemed))
    effective_subtotal = max(subtotal - sale_in.discount_amount - loyalty_discount, Decimal("0"))
    tax_amount = (effective_subtotal * TAX_RATE).quantize(Decimal("0.01"))
    total_amount = effective_subtotal + tax_amount
    loyalty_earned = int(total_amount * LOYALTY_RATE)

    sale = models.Sale(
        invoice_number=_next_invoice(db),
        customer_id=sale_in.customer_id,
        cashier_id=current_user.id,
        subtotal=subtotal,
        discount_amount=sale_in.discount_amount + loyalty_discount,
        tax_amount=tax_amount,
        total_amount=total_amount,
        payment_method=sale_in.payment_method,
        loyalty_points_earned=loyalty_earned,
        loyalty_points_redeemed=sale_in.loyalty_points_redeemed,
        notes=sale_in.notes,
    )
    db.add(sale)
    db.flush()

    for si in sale_items:
        db.add(models.SaleItem(
            sale_id=sale.id,
            book_id=si["book"].id,
            quantity=si["quantity"],
            unit_price=si["unit_price"],
            discount_pct=si["discount_pct"],
            subtotal=si["subtotal"],
        ))
        si["book"].stock_quantity -= si["quantity"]

    # Update customer loyalty points
    if sale_in.customer_id:
        customer = db.query(models.Customer).filter(models.Customer.id == sale_in.customer_id).first()
        if customer:
            customer.loyalty_points += loyalty_earned - sale_in.loyalty_points_redeemed
            # Auto-upgrade membership
            if customer.loyalty_points >= 5000:
                customer.membership_type = models.MembershipType.platinum
            elif customer.loyalty_points >= 2000:
                customer.membership_type = models.MembershipType.gold
            elif customer.loyalty_points >= 500:
                customer.membership_type = models.MembershipType.silver

    db.commit()
    db.refresh(sale)
    return sale
