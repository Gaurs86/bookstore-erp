from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
import models, schemas
from auth import get_current_user

router = APIRouter(prefix="/api/customers", tags=["customers"])


@router.get("", response_model=list[schemas.CustomerOut])
def list_customers(
    search: Optional[str] = Query(None),
    skip: int = 0, limit: int = 100,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(models.Customer).filter(models.Customer.is_active == True)
    if search:
        q = q.filter(
            models.Customer.name.ilike(f"%{search}%") |
            models.Customer.email.ilike(f"%{search}%") |
            models.Customer.phone.ilike(f"%{search}%")
        )
    return q.offset(skip).limit(limit).all()


@router.get("/{customer_id}", response_model=schemas.CustomerOut)
def get_customer(customer_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    c = db.query(models.Customer).filter(models.Customer.id == customer_id).first()
    if not c:
        raise HTTPException(404, "Customer not found")
    return c


@router.post("", response_model=schemas.CustomerOut)
def create_customer(c_in: schemas.CustomerCreate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    if c_in.email and db.query(models.Customer).filter(models.Customer.email == c_in.email).first():
        raise HTTPException(400, "Email already registered")
    c = models.Customer(**c_in.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.put("/{customer_id}", response_model=schemas.CustomerOut)
def update_customer(customer_id: int, update: schemas.CustomerUpdate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    c = db.query(models.Customer).filter(models.Customer.id == customer_id).first()
    if not c:
        raise HTTPException(404, "Customer not found")
    for field, val in update.model_dump(exclude_none=True).items():
        setattr(c, field, val)
    db.commit()
    db.refresh(c)
    return c


@router.get("/{customer_id}/sales", response_model=list[schemas.SaleOut])
def customer_sales(customer_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(models.Sale).filter(models.Sale.customer_id == customer_id).all()
