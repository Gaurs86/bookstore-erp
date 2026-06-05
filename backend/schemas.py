from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from models import UserRole, POStatus, SaleStatus, ReturnStatus, PaymentMethod, MembershipType


# ── Auth ──────────────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    password: str
    role: UserRole = UserRole.cashier


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str]
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


# ── Books ─────────────────────────────────────────────────────────────────────

class BookCreate(BaseModel):
    isbn: Optional[str] = None
    title: str
    author: Optional[str] = None
    publisher: Optional[str] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    selling_price: Decimal
    cost_price: Optional[Decimal] = None
    stock_quantity: int = 0
    reorder_level: int = 5


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    publisher: Optional[str] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    selling_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    stock_quantity: Optional[int] = None
    reorder_level: Optional[int] = None
    is_active: Optional[bool] = None


class BookOut(BaseModel):
    id: int
    isbn: Optional[str]
    title: str
    author: Optional[str]
    publisher: Optional[str]
    genre: Optional[str]
    selling_price: Decimal
    cost_price: Optional[Decimal]
    stock_quantity: int
    reorder_level: int
    is_active: bool

    class Config:
        from_attributes = True


# ── Customers ─────────────────────────────────────────────────────────────────

class CustomerCreate(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    membership_type: MembershipType = MembershipType.regular


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    membership_type: Optional[MembershipType] = None
    is_active: Optional[bool] = None


class CustomerOut(BaseModel):
    id: int
    name: str
    email: Optional[str]
    phone: Optional[str]
    address: Optional[str]
    loyalty_points: int
    membership_type: MembershipType
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ── Vendors ───────────────────────────────────────────────────────────────────

class VendorCreate(BaseModel):
    name: str
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    gst_number: Optional[str] = None


class VendorUpdate(BaseModel):
    name: Optional[str] = None
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    gst_number: Optional[str] = None
    is_active: Optional[bool] = None


class VendorOut(BaseModel):
    id: int
    name: str
    contact_person: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    address: Optional[str]
    gst_number: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


# ── Purchase Orders ───────────────────────────────────────────────────────────

class POItemCreate(BaseModel):
    book_id: int
    quantity: int
    unit_cost: Decimal


class POItemOut(BaseModel):
    id: int
    book_id: int
    book: Optional[BookOut]
    quantity: int
    unit_cost: Decimal
    subtotal: Decimal
    received_quantity: int

    class Config:
        from_attributes = True


class POCreate(BaseModel):
    vendor_id: int
    notes: Optional[str] = None
    expected_delivery: Optional[datetime] = None
    items: List[POItemCreate]


class POUpdate(BaseModel):
    notes: Optional[str] = None
    expected_delivery: Optional[datetime] = None


class POOut(BaseModel):
    id: int
    po_number: str
    vendor_id: int
    vendor: Optional[VendorOut]
    created_by: Optional[int]
    approved_by: Optional[int]
    status: POStatus
    total_amount: Decimal
    notes: Optional[str]
    expected_delivery: Optional[datetime]
    items: List[POItemOut] = []
    created_at: datetime

    class Config:
        from_attributes = True


# ── Sales / Billing ───────────────────────────────────────────────────────────

class SaleItemCreate(BaseModel):
    book_id: int
    quantity: int
    discount_pct: float = 0.0


class SaleItemOut(BaseModel):
    id: int
    book_id: int
    book: Optional[BookOut]
    quantity: int
    unit_price: Decimal
    discount_pct: float
    subtotal: Decimal

    class Config:
        from_attributes = True


class SaleCreate(BaseModel):
    customer_id: Optional[int] = None
    payment_method: PaymentMethod = PaymentMethod.cash
    discount_amount: Decimal = Decimal("0")
    loyalty_points_redeemed: int = 0
    notes: Optional[str] = None
    items: List[SaleItemCreate]


class SaleOut(BaseModel):
    id: int
    invoice_number: str
    customer_id: Optional[int]
    customer: Optional[CustomerOut]
    cashier_id: int
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    payment_method: PaymentMethod
    status: SaleStatus
    loyalty_points_earned: int
    loyalty_points_redeemed: int
    notes: Optional[str]
    items: List[SaleItemOut] = []
    created_at: datetime

    class Config:
        from_attributes = True


# ── Returns ───────────────────────────────────────────────────────────────────

class ReturnItemCreate(BaseModel):
    book_id: int
    quantity: int


class ReturnCreate(BaseModel):
    sale_id: int
    reason: Optional[str] = None
    notes: Optional[str] = None
    items: List[ReturnItemCreate]


class ReturnDecision(BaseModel):
    status: ReturnStatus  # approved or rejected
    refund_method: Optional[PaymentMethod] = None
    notes: Optional[str] = None


class ReturnItemOut(BaseModel):
    id: int
    book_id: int
    book: Optional[BookOut]
    quantity: int
    refund_amount: Decimal

    class Config:
        from_attributes = True


class ReturnOut(BaseModel):
    id: int
    return_number: str
    sale_id: int
    customer_id: Optional[int]
    reason: Optional[str]
    status: ReturnStatus
    processed_by: Optional[int]
    refund_amount: Decimal
    refund_method: Optional[PaymentMethod]
    notes: Optional[str]
    items: List[ReturnItemOut] = []
    created_at: datetime
    processed_at: Optional[datetime]

    class Config:
        from_attributes = True
