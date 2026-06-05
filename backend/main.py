from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
import models  # noqa – registers all models with Base
from routers import auth, books, customers, billing, returns, reports
from routers.vendors import router as vendors_router, po_router

# Create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Bookstore ERP", version="1.0.0", docs_url="/api/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(books.router)
app.include_router(customers.router)
app.include_router(billing.router)
app.include_router(returns.router)
app.include_router(reports.router)
app.include_router(vendors_router)
app.include_router(po_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Bookstore ERP"}
