from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, and_
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from database import get_db
import models
from auth import get_current_user

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), _=Depends(get_current_user)):
    today = datetime.utcnow().date()
    month_start = today.replace(day=1)

    today_sales = db.query(func.count(models.Sale.id), func.sum(models.Sale.total_amount)).filter(
        func.date(models.Sale.created_at) == today
    ).first()

    month_sales = db.query(func.count(models.Sale.id), func.sum(models.Sale.total_amount)).filter(
        func.date(models.Sale.created_at) >= month_start
    ).first()

    total_books = db.query(func.count(models.Book.id)).filter(models.Book.is_active == True).scalar()
    low_stock = db.query(func.count(models.Book.id)).filter(
        models.Book.is_active == True,
        models.Book.stock_quantity <= models.Book.reorder_level
    ).scalar()

    pending_returns = db.query(func.count(models.Return.id)).filter(
        models.Return.status == models.ReturnStatus.pending
    ).scalar()

    pending_pos = db.query(func.count(models.PurchaseOrder.id)).filter(
        models.PurchaseOrder.status == models.POStatus.pending
    ).scalar()

    total_customers = db.query(func.count(models.Customer.id)).filter(
        models.Customer.is_active == True
    ).scalar()

    return {
        "today_transactions": today_sales[0] or 0,
        "today_revenue": float(today_sales[1] or 0),
        "month_transactions": month_sales[0] or 0,
        "month_revenue": float(month_sales[1] or 0),
        "total_books": total_books or 0,
        "low_stock_books": low_stock or 0,
        "pending_returns": pending_returns or 0,
        "pending_purchase_orders": pending_pos or 0,
        "total_customers": total_customers or 0,
    }


@router.get("/sales-by-day")
def sales_by_day(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    since = datetime.utcnow() - timedelta(days=days)
    rows = db.query(
        func.date(models.Sale.created_at).label("date"),
        func.count(models.Sale.id).label("count"),
        func.sum(models.Sale.total_amount).label("revenue"),
    ).filter(models.Sale.created_at >= since).group_by(
        func.date(models.Sale.created_at)
    ).order_by(func.date(models.Sale.created_at)).all()

    return [{"date": str(r.date), "count": r.count, "revenue": float(r.revenue or 0)} for r in rows]


@router.get("/top-books")
def top_books(limit: int = Query(10), db: Session = Depends(get_db), _=Depends(get_current_user)):
    rows = db.query(
        models.Book.title,
        models.Book.author,
        func.sum(models.SaleItem.quantity).label("units_sold"),
        func.sum(models.SaleItem.subtotal).label("revenue"),
    ).join(models.SaleItem, models.Book.id == models.SaleItem.book_id).group_by(
        models.Book.id, models.Book.title, models.Book.author
    ).order_by(func.sum(models.SaleItem.quantity).desc()).limit(limit).all()

    return [{"title": r.title, "author": r.author, "units_sold": r.units_sold, "revenue": float(r.revenue or 0)} for r in rows]


@router.get("/low-stock")
def low_stock_report(db: Session = Depends(get_db), _=Depends(get_current_user)):
    books = db.query(models.Book).filter(
        models.Book.is_active == True,
        models.Book.stock_quantity <= models.Book.reorder_level
    ).order_by(models.Book.stock_quantity).all()

    return [{"id": b.id, "title": b.title, "author": b.author, "stock": b.stock_quantity, "reorder_level": b.reorder_level} for b in books]


@router.get("/revenue-by-genre")
def revenue_by_genre(db: Session = Depends(get_db), _=Depends(get_current_user)):
    rows = db.query(
        models.Book.genre,
        func.sum(models.SaleItem.subtotal).label("revenue"),
        func.sum(models.SaleItem.quantity).label("units"),
    ).join(models.SaleItem, models.Book.id == models.SaleItem.book_id).group_by(
        models.Book.genre
    ).order_by(func.sum(models.SaleItem.subtotal).desc()).all()

    return [{"genre": r.genre or "Unknown", "revenue": float(r.revenue or 0), "units": r.units} for r in rows]
