import os
import secrets
from datetime import datetime, timedelta
from typing import Optional, List
from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, func
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship

from pydantic import BaseModel
from jose import JWTError, jwt
import bcrypt as _bcrypt_lib

# --- Config ---
SECRET_KEY = os.getenv("SESSION_SECRET", secrets.token_hex(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

BASE_DIR = Path(__file__).parent
# Allow DB path override via env var (used on Render with a persistent disk)
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "erp.db")))
DATABASE_URL = f"sqlite:///{DB_PATH}"

# --- DB ---
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- Auth ---
security = HTTPBearer(auto_error=False)


# --- Models ---
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="sales_rep")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    customers = relationship("Customer", back_populates="assigned_rep", foreign_keys="Customer.assigned_to")
    sales = relationship("Sale", back_populates="sales_rep", foreign_keys="Sale.sales_rep_id")


class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    company = Column(String, nullable=True)
    address = Column(Text, nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String, default="active")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    assigned_rep = relationship("User", back_populates="customers", foreign_keys=[assigned_to])
    sales = relationship("Sale", back_populates="customer")


class Sale(Base):
    __tablename__ = "sales"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    sales_rep_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String, default="pending")
    description = Column(Text, nullable=True)
    sale_date = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    customer = relationship("Customer", back_populates="sales")
    sales_rep = relationship("User", back_populates="sales", foreign_keys=[sales_rep_id])


# --- Pydantic Schemas ---
class LoginRequest(BaseModel):
    email: str
    password: str


class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: str = "sales_rep"


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


class CustomerCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    address: Optional[str] = None
    assigned_to: Optional[int] = None
    status: str = "active"
    notes: Optional[str] = None


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    address: Optional[str] = None
    assigned_to: Optional[int] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class SaleCreate(BaseModel):
    customer_id: int
    sales_rep_id: int
    amount: float
    status: str = "pending"
    description: Optional[str] = None
    sale_date: Optional[datetime] = None


class SaleUpdate(BaseModel):
    customer_id: Optional[int] = None
    sales_rep_id: Optional[int] = None
    amount: Optional[float] = None
    status: Optional[str] = None
    description: Optional[str] = None
    sale_date: Optional[datetime] = None


# --- Helpers ---
def verify_password(plain: str, hashed: str) -> bool:
    return _bcrypt_lib.checkpw(plain.encode(), hashed.encode())


def hash_password(password: str) -> str:
    return _bcrypt_lib.hashpw(password.encode(), _bcrypt_lib.gensalt()).decode()


def create_token(user_id: int):
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if not creds:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


def user_to_dict(u: User):
    return {
        "id": u.id, "name": u.name, "email": u.email,
        "role": u.role, "is_active": u.is_active,
        "created_at": u.created_at.isoformat(),
    }


def customer_to_dict(c: Customer):
    return {
        "id": c.id, "name": c.name, "email": c.email, "phone": c.phone,
        "company": c.company, "address": c.address, "assigned_to": c.assigned_to,
        "assigned_rep_name": c.assigned_rep.name if c.assigned_rep else None,
        "status": c.status, "notes": c.notes,
        "created_at": c.created_at.isoformat(),
    }


def sale_to_dict(s: Sale):
    return {
        "id": s.id, "customer_id": s.customer_id,
        "customer_name": s.customer.name if s.customer else None,
        "customer_company": s.customer.company if s.customer else None,
        "sales_rep_id": s.sales_rep_id,
        "sales_rep_name": s.sales_rep.name if s.sales_rep else None,
        "amount": s.amount, "status": s.status, "description": s.description,
        "sale_date": s.sale_date.isoformat(),
        "created_at": s.created_at.isoformat(),
    }


# --- App ---
app = FastAPI(title="ERP System", docs_url="/api/docs", openapi_url="/api/openapi.json")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Health ---
@app.get("/api/healthz")
def healthz():
    return {"status": "ok"}


# --- Auth ---
@app.post("/api/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email, User.is_active == True).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_token(user.id)
    return {"token": token, "user": user_to_dict(user)}


@app.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return user_to_dict(current_user)


# --- Users ---
@app.get("/api/users")
def list_users(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    users = db.query(User).filter(User.is_active == True).all()
    return [user_to_dict(u) for u in users]


@app.post("/api/users")
def create_user(req: UserCreate, current_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == req.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(name=req.name, email=req.email, password_hash=hash_password(req.password), role=req.role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user_to_dict(user)


@app.put("/api/users/{user_id}")
def update_user(user_id: int, req: UserUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    data = req.model_dump(exclude_none=True)
    for k, v in data.items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user_to_dict(user)


@app.delete("/api/users/{user_id}")
def delete_user(user_id: int, current_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    user.is_active = False
    db.commit()
    return {"ok": True}


# --- Customers ---
@app.get("/api/customers")
def list_customers(
    search: Optional[str] = None,
    status: Optional[str] = None,
    assigned_to: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Customer)
    if search:
        q = q.filter(
            Customer.name.ilike(f"%{search}%") |
            Customer.company.ilike(f"%{search}%") |
            Customer.email.ilike(f"%{search}%")
        )
    if status:
        q = q.filter(Customer.status == status)
    if assigned_to:
        q = q.filter(Customer.assigned_to == assigned_to)
    return [customer_to_dict(c) for c in q.order_by(Customer.created_at.desc()).all()]


@app.post("/api/customers")
def create_customer(req: CustomerCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = Customer(**req.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return customer_to_dict(c)


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Customer).filter(Customer.id == customer_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer_to_dict(c)


@app.put("/api/customers/{customer_id}")
def update_customer(customer_id: int, req: CustomerUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Customer).filter(Customer.id == customer_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")
    for k, v in req.model_dump(exclude_none=True).items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return customer_to_dict(c)


@app.delete("/api/customers/{customer_id}")
def delete_customer(customer_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Customer).filter(Customer.id == customer_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")
    db.delete(c)
    db.commit()
    return {"ok": True}


# --- Sales ---
@app.get("/api/sales")
def list_sales(
    customer_id: Optional[int] = None,
    sales_rep_id: Optional[int] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Sale)
    if customer_id:
        q = q.filter(Sale.customer_id == customer_id)
    if sales_rep_id:
        q = q.filter(Sale.sales_rep_id == sales_rep_id)
    if status:
        q = q.filter(Sale.status == status)
    return [sale_to_dict(s) for s in q.order_by(Sale.sale_date.desc()).all()]


@app.post("/api/sales")
def create_sale(req: SaleCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = req.model_dump()
    if data.get("sale_date") is None:
        data["sale_date"] = datetime.utcnow()
    s = Sale(**data)
    db.add(s)
    db.commit()
    db.refresh(s)
    return sale_to_dict(s)


@app.get("/api/sales/{sale_id}")
def get_sale(sale_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(Sale).filter(Sale.id == sale_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Sale not found")
    return sale_to_dict(s)


@app.put("/api/sales/{sale_id}")
def update_sale(sale_id: int, req: SaleUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(Sale).filter(Sale.id == sale_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Sale not found")
    for k, v in req.model_dump(exclude_none=True).items():
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return sale_to_dict(s)


@app.delete("/api/sales/{sale_id}")
def delete_sale(sale_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(Sale).filter(Sale.id == sale_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Sale not found")
    db.delete(s)
    db.commit()
    return {"ok": True}


# --- Dashboard ---
@app.get("/api/dashboard/stats")
def dashboard_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    total_customers = db.query(func.count(Customer.id)).scalar() or 0
    total_sales = db.query(func.count(Sale.id)).scalar() or 0
    total_revenue = db.query(func.sum(Sale.amount)).filter(Sale.status == "won").scalar() or 0
    pending_count = db.query(func.count(Sale.id)).filter(Sale.status == "pending").scalar() or 0
    won_count = db.query(func.count(Sale.id)).filter(Sale.status == "won").scalar() or 0
    lost_count = db.query(func.count(Sale.id)).filter(Sale.status == "lost").scalar() or 0
    in_progress_count = db.query(func.count(Sale.id)).filter(Sale.status == "in_progress").scalar() or 0

    reps = (
        db.query(User.id, User.name, func.count(Sale.id).label("deals"), func.sum(Sale.amount).label("total"))
        .outerjoin(Sale, Sale.sales_rep_id == User.id)
        .filter(User.is_active == True)
        .group_by(User.id)
        .all()
    )

    return {
        "total_customers": total_customers,
        "total_sales": total_sales,
        "total_revenue": round(float(total_revenue), 2),
        "pending_count": pending_count,
        "won_count": won_count,
        "lost_count": lost_count,
        "in_progress_count": in_progress_count,
        "sales_by_rep": [
            {"id": r.id, "name": r.name, "deals": r.deals or 0, "total": round(float(r.total or 0), 2)}
            for r in reps
        ],
    }


@app.get("/api/dashboard/recent-sales")
def recent_sales(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sales = db.query(Sale).order_by(Sale.created_at.desc()).limit(8).all()
    return [sale_to_dict(s) for s in sales]


# --- Seed & Startup ---
def seed_db(db: Session):
    if db.query(User).count() > 0:
        return

    admin = User(name="Admin User", email="admin@company.com", password_hash=hash_password("admin123"), role="admin")
    db.add(admin)

    rep_data = [
        ("Alice Johnson", "alice@company.com"),
        ("Bob Smith", "bob@company.com"),
        ("Carol White", "carol@company.com"),
    ]
    reps = []
    for name, email in rep_data:
        r = User(name=name, email=email, password_hash=hash_password("password123"), role="sales_rep")
        db.add(r)
        reps.append(r)
    db.commit()
    db.refresh(admin)
    for r in reps:
        db.refresh(r)

    customers_data = [
        ("Acme Corp", "contact@acme.com", "+1-555-0101", "Acme Corporation", "123 Main St, New York", reps[0].id, "active"),
        ("TechStart Inc", "info@techstart.io", "+1-555-0102", "TechStart Inc", "456 Oak Ave, San Francisco", reps[0].id, "active"),
        ("Global Trade Ltd", "sales@globaltrade.com", "+1-555-0103", "Global Trade Ltd", "789 Pine Rd, Chicago", reps[1].id, "active"),
        ("Summit Partners", "hello@summit.co", "+1-555-0104", "Summit Partners", "321 Elm St, Boston", reps[1].id, "lead"),
        ("BlueSky Media", "contact@bluesky.media", "+1-555-0105", "BlueSky Media", "654 Maple Dr, Austin", reps[2].id, "active"),
        ("Pioneer Solutions", "info@pioneer.solutions", "+1-555-0106", "Pioneer Solutions", "987 Cedar Ln, Seattle", reps[2].id, "inactive"),
        ("Nexus Industries", "office@nexus.ind", "+1-555-0107", "Nexus Industries", "147 Birch Blvd, Denver", reps[0].id, "lead"),
        ("Orbit Systems", "team@orbit.sys", "+1-555-0108", "Orbit Systems", "258 Walnut Way, Miami", reps[1].id, "active"),
    ]
    customers = []
    for name, email, phone, company, address, assigned_to, status in customers_data:
        c = Customer(name=name, email=email, phone=phone, company=company, address=address, assigned_to=assigned_to, status=status)
        db.add(c)
        customers.append(c)
    db.commit()
    for c in customers:
        db.refresh(c)

    sales_data = [
        (customers[0], reps[0].id, 15000, "won", "Annual software license"),
        (customers[1], reps[0].id, 8500, "in_progress", "Consulting package Q1"),
        (customers[2], reps[1].id, 25000, "won", "Hardware procurement deal"),
        (customers[3], reps[1].id, 3200, "pending", "Service retainer agreement"),
        (customers[4], reps[2].id, 18000, "won", "Product bulk order"),
        (customers[5], reps[2].id, 9800, "lost", "Implementation project"),
        (customers[6], reps[0].id, 45000, "in_progress", "Support contract renewal"),
        (customers[7], reps[1].id, 7500, "pending", "New module integration"),
        (customers[0], reps[0].id, 12000, "won", "Expansion license Q2"),
        (customers[2], reps[1].id, 22000, "pending", "Regional distribution deal"),
    ]
    for i, (c, rep_id, amount, status, desc) in enumerate(sales_data):
        s = Sale(
            customer_id=c.id,
            sales_rep_id=rep_id,
            amount=amount,
            status=status,
            description=desc,
            sale_date=datetime.utcnow() - timedelta(days=i * 4),
        )
        db.add(s)
    db.commit()


@app.get("/api/healthz")
def healthz():
    return {"status": "ok"}


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_db(db)
    finally:
        db.close()


# --- Serve built frontend (production) ---
# Vite builds to artifacts/erp-frontend/dist relative to repo root.
# Path from this file: ../../erp-frontend/dist
DIST_DIR = (BASE_DIR / "../../erp-frontend/dist").resolve()

if DIST_DIR.exists():
    # Serve /assets/* and other static files
    app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        """Catch-all: serve index.html for SPA routing, or exact file if it exists."""
        target = DIST_DIR / full_path
        if target.is_file():
            return FileResponse(target)
        return FileResponse(DIST_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
