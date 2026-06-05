"""
Run once to seed the database with sample data.
Usage:  python seed.py
"""
from database import SessionLocal, engine, Base
import models
from auth import hash_password
from decimal import Decimal
from datetime import datetime

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# ── Users ─────────────────────────────────────────────────────────────────────
users = [
    models.User(username="admin", email="admin@bookstore.com", full_name="Admin User",
                password_hash=hash_password("admin123"), role=models.UserRole.admin),
    models.User(username="manager", email="manager@bookstore.com", full_name="Store Manager",
                password_hash=hash_password("manager123"), role=models.UserRole.manager),
    models.User(username="cashier1", email="cashier@bookstore.com", full_name="John Cashier",
                password_hash=hash_password("cashier123"), role=models.UserRole.cashier),
]
db.add_all(users)
db.commit()
print("✅ Users created")

# ── Books ─────────────────────────────────────────────────────────────────────
books = [
    models.Book(isbn="978-0-06-112008-4", title="To Kill a Mockingbird", author="Harper Lee",
                publisher="HarperCollins", genre="Fiction", selling_price=Decimal("399"),
                cost_price=Decimal("200"), stock_quantity=25, reorder_level=5),
    models.Book(isbn="978-0-7432-7357-1", title="1984", author="George Orwell",
                publisher="Signet Classic", genre="Dystopia", selling_price=Decimal("349"),
                cost_price=Decimal("180"), stock_quantity=3, reorder_level=5),
    models.Book(isbn="978-0-7432-7356-4", title="The Great Gatsby", author="F. Scott Fitzgerald",
                publisher="Scribner", genre="Fiction", selling_price=Decimal("299"),
                cost_price=Decimal("150"), stock_quantity=15, reorder_level=5),
    models.Book(isbn="978-0-14-028329-7", title="The Catcher in the Rye", author="J.D. Salinger",
                publisher="Little, Brown", genre="Coming-of-Age", selling_price=Decimal("349"),
                cost_price=Decimal("175"), stock_quantity=8, reorder_level=5),
    models.Book(isbn="978-0-316-76948-0", title="Brave New World", author="Aldous Huxley",
                publisher="Harper Perennial", genre="Dystopia", selling_price=Decimal("399"),
                cost_price=Decimal("200"), stock_quantity=12, reorder_level=5),
    models.Book(isbn="978-0-7432-7353-3", title="The Alchemist", author="Paulo Coelho",
                publisher="HarperOne", genre="Adventure", selling_price=Decimal("449"),
                cost_price=Decimal("225"), stock_quantity=2, reorder_level=5),
    models.Book(isbn="978-0-525-55360-5", title="Atomic Habits", author="James Clear",
                publisher="Avery", genre="Self-Help", selling_price=Decimal("599"),
                cost_price=Decimal("300"), stock_quantity=20, reorder_level=8),
    models.Book(isbn="978-1-5011-5452-4", title="Sapiens", author="Yuval Noah Harari",
                publisher="Harper Perennial", genre="History", selling_price=Decimal("699"),
                cost_price=Decimal("350"), stock_quantity=10, reorder_level=5),
]
db.add_all(books)
db.commit()
print("✅ Books created")

# ── Vendors ───────────────────────────────────────────────────────────────────
vendors = [
    models.Vendor(name="HarperCollins India", contact_person="Ravi Sharma",
                  email="orders@harpercollins.in", phone="9876543210",
                  gst_number="27AAAAA0000A1Z5"),
    models.Vendor(name="Penguin Random House", contact_person="Priya Nair",
                  email="trade@penguinbooks.in", phone="9123456789",
                  gst_number="07BBBBB1111B1Z3"),
    models.Vendor(name="Westland Publications", contact_person="Arun Mehta",
                  email="sales@westlandbooks.in", phone="9000000001"),
]
db.add_all(vendors)
db.commit()
print("✅ Vendors created")

# ── Customers ─────────────────────────────────────────────────────────────────
customers = [
    models.Customer(name="Ananya Reddy", email="ananya@example.com", phone="9800000001",
                    loyalty_points=250, membership_type=models.MembershipType.regular),
    models.Customer(name="Vikram Singh", email="vikram@example.com", phone="9800000002",
                    loyalty_points=1500, membership_type=models.MembershipType.silver),
    models.Customer(name="Meena Iyer", email="meena@example.com", phone="9800000003",
                    loyalty_points=3200, membership_type=models.MembershipType.gold),
]
db.add_all(customers)
db.commit()
print("✅ Customers created")

db.close()
print("\n🎉 Seed complete! Login: admin / admin123")
