from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
import models, schemas
from auth import get_current_user, require_manager_or_admin

router = APIRouter(prefix="/api/books", tags=["books"])


@router.get("", response_model=list[schemas.BookOut])
def list_books(
    search: Optional[str] = Query(None),
    genre: Optional[str] = Query(None),
    low_stock: bool = Query(False),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(models.Book).filter(models.Book.is_active == True)
    if search:
        q = q.filter(
            models.Book.title.ilike(f"%{search}%") |
            models.Book.author.ilike(f"%{search}%") |
            models.Book.isbn.ilike(f"%{search}%")
        )
    if genre:
        q = q.filter(models.Book.genre == genre)
    if low_stock:
        q = q.filter(models.Book.stock_quantity <= models.Book.reorder_level)
    return q.offset(skip).limit(limit).all()


@router.get("/{book_id}", response_model=schemas.BookOut)
def get_book(book_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(404, "Book not found")
    return book


@router.post("", response_model=schemas.BookOut)
def create_book(book_in: schemas.BookCreate, db: Session = Depends(get_db), _=Depends(require_manager_or_admin)):
    if book_in.isbn and db.query(models.Book).filter(models.Book.isbn == book_in.isbn).first():
        raise HTTPException(400, "ISBN already exists")
    book = models.Book(**book_in.model_dump())
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.put("/{book_id}", response_model=schemas.BookOut)
def update_book(book_id: int, update: schemas.BookUpdate, db: Session = Depends(get_db), _=Depends(require_manager_or_admin)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(404, "Book not found")
    for field, val in update.model_dump(exclude_none=True).items():
        setattr(book, field, val)
    db.commit()
    db.refresh(book)
    return book


@router.patch("/{book_id}/stock", response_model=schemas.BookOut)
def adjust_stock(book_id: int, adjustment: int, db: Session = Depends(get_db), _=Depends(require_manager_or_admin)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(404, "Book not found")
    book.stock_quantity += adjustment
    if book.stock_quantity < 0:
        raise HTTPException(400, "Stock cannot go negative")
    db.commit()
    db.refresh(book)
    return book


@router.delete("/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db), _=Depends(require_manager_or_admin)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(404, "Book not found")
    book.is_active = False
    db.commit()
    return {"message": "Book deactivated"}
