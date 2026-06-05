# 📚 Bookstore ERP

A full-featured ERP system for bookstore management. Built with **FastAPI + PostgreSQL** (backend) and **React** (frontend).

---

## Features

| Module | Description |
|---|---|
| **Point of Sale** | Scan/search books, add to cart, apply discounts, loyalty points redemption, print receipt |
| **Inventory** | Book catalog with stock levels, low-stock alerts, reorder tracking |
| **Customers** | Customer profiles, loyalty points, auto membership tiers (Regular → Silver → Gold → Platinum) |
| **Vendors** | Vendor directory with GST details |
| **Purchase Orders** | Full PO workflow: Draft → Submit → Approve → Receive (auto-updates stock) |
| **Returns** | Return requests with manager approval, auto stock restock on approval |
| **Reports** | Revenue charts, top-selling books, genre breakdown, low-stock report |
| **User Management** | Role-based access: Admin / Manager / Cashier |

---

## Quick Start (Docker)

### Prerequisites
- Docker + Docker Compose installed

### Steps

```bash
# 1. Clone / unzip this project
cd bookstore-erp

# 2. Start all services
docker compose up --build -d

# 3. Wait ~15 seconds for PostgreSQL to initialize, then seed sample data
docker compose exec backend python seed.py

# 4. Open the app
open http://localhost:3000
```

---

## Default Credentials

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Manager | `manager` | `manager123` |
| Cashier | `cashier1` | `cashier123` |

---

## Local Development (without Docker)

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your PostgreSQL credentials

# Run migrations (tables auto-created on startup)
uvicorn main:app --reload --port 8000

# Seed data
python seed.py
```

### Frontend

Just open `frontend/index.html` in a browser, or serve it with any static server:

```bash
cd frontend
python -m http.server 3000
```

> **Note:** The frontend calls `/api/...` — in local dev, set `const BASE = 'http://localhost:8000/api'` in `index.html`.

---

## API Documentation

After starting the backend, visit: [http://localhost:8000/api/docs](http://localhost:8000/api/docs)

---

## Role Permissions

| Feature | Admin | Manager | Cashier |
|---|---|---|---|
| POS / Create Sales | ✅ | ✅ | ✅ |
| View Inventory | ✅ | ✅ | ✅ |
| Edit Books | ✅ | ✅ | ❌ |
| Manage Customers | ✅ | ✅ | ✅ |
| Vendors & POs | ✅ | ✅ | View only |
| Approve POs | ✅ | ✅ | ❌ |
| Approve Returns | ✅ | ✅ | ❌ |
| Reports | ✅ | ✅ | ❌ |
| User Management | ✅ | ❌ | ❌ |

---

## Project Structure

```
bookstore-erp/
├── backend/
│   ├── main.py           # FastAPI app entry point
│   ├── models.py         # SQLAlchemy ORM models
│   ├── schemas.py        # Pydantic request/response schemas
│   ├── auth.py           # JWT authentication & role guards
│   ├── database.py       # DB connection & session
│   ├── seed.py           # Sample data seeder
│   ├── requirements.txt
│   └── routers/
│       ├── auth.py       # Login, user CRUD
│       ├── books.py      # Inventory management
│       ├── billing.py    # Sales / POS
│       ├── customers.py  # Customer management
│       ├── vendors.py    # Vendors + Purchase Orders
│       ├── returns.py    # Returns & approvals
│       └── reports.py    # Analytics endpoints
├── frontend/
│   └── index.html        # Single-file React SPA
├── docker-compose.yml
├── nginx.conf
└── README.md
```
