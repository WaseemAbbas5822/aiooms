import csv
import io
import math
import os
import re
import secrets
import time
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()

import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

import admin
import analytics
import meta
import models
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)


def add_missing_columns():
    """create_all never alters old tables, so add columns introduced later (SQLite)."""
    new = [("messages", "chat_token", "VARCHAR"), ("orders", "address", "VARCHAR DEFAULT ''"),
           ("orders", "product_id", "INTEGER"), ("orders", "courier", "VARCHAR DEFAULT ''"),
           ("orders", "tracking_number", "VARCHAR DEFAULT ''"), ("messages", "mid", "VARCHAR"),
           ("vendors", "token_version", "INTEGER DEFAULT 0"),
           ("vendors", "plan", "VARCHAR DEFAULT 'free'"), ("vendors", "plan_request", "BOOLEAN DEFAULT 0")]
    with engine.begin() as c:
        for table, col, ddl in new:
            have = {r[1] for r in c.exec_driver_sql(f"PRAGMA table_info({table})")}
            if col not in have:
                c.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
        # SQLite cannot add a UNIQUE column with ALTER, so the rule comes from an index
        c.exec_driver_sql("CREATE UNIQUE INDEX IF NOT EXISTS ix_messages_mid ON messages (mid)")
        c.exec_driver_sql(
            "UPDATE orders SET product_id=(SELECT product_id FROM variants WHERE variants.id=orders.variant_id)"
            " WHERE product_id IS NULL"
        )


if engine.dialect.name == "sqlite":  # Postgres gets every column from create_all
    add_missing_columns()


def load_secret_key() -> str:
    """SECRET_KEY from the environment, else a random key kept in backend/.secret_key."""
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    f = Path(__file__).parent / ".secret_key"
    if not f.exists():
        f.write_text(secrets.token_urlsafe(48))
    return f.read_text().strip()


SECRET_KEY = load_secret_key()
UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
ALGORITHM = "HS256"
TOKEN_HOURS = 24

ORDER_STATUSES = ["Pending", "Confirmed", "Dispatched", "Delivered", "Returned", "Cancelled"]
# Allowed next statuses. Returned and Cancelled are final (stock is restored once).
TRANSITIONS = {
    "Pending": ["Confirmed", "Cancelled"],
    "Confirmed": ["Dispatched", "Cancelled"],
    "Dispatched": ["Delivered", "Returned"],
    "Delivered": ["Returned"],
    "Returned": [],
    "Cancelled": [],
}
CHANNELS = ["shop", "facebook", "instagram"]

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")

app = FastAPI(title="AIOOMS API")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"(http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+):3000|https://[a-zA-Z0-9-]+\.vercel\.app)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(meta.router)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


# ---------- Schemas ----------
class RegisterIn(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    shop_name: str = Field(min_length=1)


class VariantIn(BaseModel):
    id: Optional[int] = None  # set when editing, so existing variants (and their orders) keep their id
    size: str = ""
    colour: str = ""
    stock: int = Field(default=0, ge=0)


class ProductIn(BaseModel):
    title: str = Field(min_length=1)
    description: str = ""
    price: float = Field(ge=0)
    image_url: str = ""
    low_stock_level: int = Field(default=5, ge=0)
    variants: List[VariantIn] = Field(min_length=1)  # an order needs a variant to take stock from


class CustomerMessageIn(BaseModel):
    customer_name: str = Field(min_length=1, max_length=100)
    customer_contact: str = Field(default="", max_length=100)
    text: str = Field(min_length=1, max_length=1000)
    product_id: Optional[int] = None
    chat_token: Optional[str] = Field(default=None, max_length=64)


class ReplyIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class SimMessageIn(BaseModel):
    customer_name: str = Field(min_length=1, max_length=100)
    channel: str
    text: str = Field(min_length=1, max_length=1000)
    product_id: Optional[int] = None


class OrderIn(BaseModel):
    message_id: int
    variant_id: int
    quantity: int = Field(ge=1)
    phone: str = Field(default="", max_length=100)
    address: str = Field(default="", max_length=300)


class StatusIn(BaseModel):
    status: str


class TrackingIn(BaseModel):
    courier: str = Field(default="", max_length=100)
    tracking_number: str = Field(default="", max_length=100)


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    shop_name: str = Field(min_length=1, max_length=100)
    shop_slug: Optional[str] = Field(default=None, max_length=60)


class PasswordIn(BaseModel):
    current: str
    new: str = Field(min_length=8, max_length=72)


class ConnectIn(BaseModel):
    page_id: str
    access_token: str


# ---------- Helpers ----------
# cost 10 is the usual bcrypt minimum; the default 12 made every login and sign-up take ~0.6 s on a normal laptop
BCRYPT_ROUNDS = 10


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def make_slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def make_token(vendor: models.Vendor) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    payload = {"sub": str(vendor.id), "exp": expires, "ver": vendor.token_version or 0}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def current_vendor(
    token: str = Depends(oauth2), db: Session = Depends(get_db)
) -> models.Vendor:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        vendor_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    vendor = db.get(models.Vendor, vendor_id)
    if vendor is None:
        raise HTTPException(status_code=401, detail="Vendor not found")
    if payload.get("ver", 0) != (vendor.token_version or 0):
        raise HTTPException(status_code=401, detail="Password was changed, please log in again")
    if vendor.is_active is False:
        raise HTTPException(status_code=401, detail="Account suspended")
    return vendor


def current_admin(vendor: models.Vendor = Depends(current_vendor)) -> models.Vendor:
    if vendor.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access only")
    return vendor


def product_out(p: models.Product) -> dict:
    return {
        "id": p.id,
        "title": p.title,
        "description": p.description,
        "price": p.price,
        "image_url": p.image_url,
        "low_stock_level": p.low_stock_level,
        "variants": [
            {"id": v.id, "size": v.size, "colour": v.colour, "stock": v.stock}
            for v in p.variants
        ],
        "low_stock": any(v.stock <= p.low_stock_level for v in p.variants),
    }


def same_name(text: str) -> str:
    """'Lawn  Suit ' and 'lawn suit' are the same name to a customer."""
    return " ".join(text.split()).casefold()


def looks_alike(text: str) -> str:
    """'Naseem Mart'/'NaseemMart' and 'Sara Collection'/'Sara Collections' read as the same to a customer."""
    return re.sub(r"[^a-z0-9]", "", text.casefold()).rstrip("s")


FREE_PRODUCT_LIMIT = 20  # shortcut: one free plan for everyone, no paid plans or payment yet


def check_plan_limit(db: Session, vendor: models.Vendor, adding: int = 1) -> None:
    if (vendor.plan or "free") != "free":
        return
    have = db.query(models.Product).filter_by(vendor_id=vendor.id).count()
    if have + adding > FREE_PRODUCT_LIMIT:
        raise HTTPException(status_code=403, detail=(
            f"The Free plan allows up to {FREE_PRODUCT_LIMIT} products (you have {have}). Upgrade to add more."))

def check_product(db: Session, vendor: models.Vendor, data: "ProductIn", skip_id: Optional[int] = None) -> None:
    """Stop near-duplicates that would confuse the seller and the order form."""
    for p in db.query(models.Product).filter_by(vendor_id=vendor.id):
        if p.id != skip_id and same_name(p.title) == same_name(data.title):
            raise HTTPException(status_code=409, detail=(
                f"You already have a product called '{p.title}'. Edit that one to add sizes or stock, "
                "or give this one a different name."))
    seen = set()
    for v in data.variants:
        key = (same_name(v.size), same_name(v.colour))
        if key in seen:
            raise HTTPException(status_code=400, detail=(
                f"{v.size or '-'} / {v.colour or '-'} is listed twice. Put all its stock in one row."))
        seen.add(key)


def own_product(db: Session, vendor: models.Vendor, product_id: int) -> models.Product:
    p = db.get(models.Product, product_id)
    if p is None or p.vendor_id != vendor.id:
        raise HTTPException(status_code=404, detail="Product not found")
    return p


def message_out(m: models.Message) -> dict:
    product = None
    if m.product is not None:
        product = {
            "id": m.product.id,
            "title": m.product.title,
            "variants": [
                {"id": v.id, "size": v.size, "colour": v.colour, "stock": v.stock}
                for v in m.product.variants
            ],
        }
    return {
        "id": m.id,
        "customer_name": m.customer_name,
        "customer_contact": m.customer_contact,
        "channel": m.channel,
        "direction": m.direction,
        "thread": m.chat_token or m.customer_contact or m.customer_name,  # one chat per customer
        "text": m.text,
        "created_at": m.created_at.isoformat() if m.created_at else None,
        "product": product,
    }


def order_out(o: models.Order) -> dict:
    return {
        "id": o.id,
        "customer_name": o.customer_name,
        "customer_contact": o.customer_contact,
        "address": o.address or "",
        "channel": o.message.channel if o.message else "",
        "courier": o.courier or "",
        "tracking_number": o.tracking_number or "",
        "next_statuses": TRANSITIONS.get(o.status, []),
        "product_title": o.product_title,
        "variant_label": o.variant_label,
        "quantity": o.quantity,
        "unit_price": o.unit_price,
        "total": o.unit_price * o.quantity,
        "status": o.status,
        "created_at": o.created_at.isoformat() if o.created_at else None,
    }


# ---------- Routes: basic and auth (Feature 1) ----------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.query(models.Vendor).filter_by(email=email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    base = make_slug(data.shop_name) or "shop"
    slug, n = base, 1
    while db.query(models.Vendor).filter_by(shop_slug=slug).first():
        n += 1
        slug = f"{base}-{n}"

    vendor = models.Vendor(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        shop_name=data.shop_name,
        shop_slug=slug,
    )
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    # the token lets the new seller go straight to the dashboard instead of logging in again
    out = {"id": vendor.id, "shop_slug": vendor.shop_slug, "access_token": make_token(vendor)}
    # allowed (different sellers can share a name), but customers may mix the two shops up
    other = next((v for v in db.query(models.Vendor).filter(models.Vendor.id != vendor.id)
                  if v.role != "admin" and looks_alike(v.shop_name) == looks_alike(data.shop_name)), None)
    if other:
        out["warning"] = (f"A shop called '{other.shop_name}' already exists (/business/{other.shop_slug}). "
                          f"Customers may mix the two up, so always share your own link: /business/{slug}.")
    elif slug != base:
        out["warning"] = (f"Another shop already uses a name like '{data.shop_name}', so your shop link is "
                          f"/business/{slug}. Share this exact link with customers so they reach your shop.")
    return out


@app.post("/auth/login")
def login(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    vendor = db.query(models.Vendor).filter_by(email=form.username.lower()).first()
    if vendor is None or not verify_password(form.password, vendor.password_hash):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    if vendor.is_active is False:
        raise HTTPException(status_code=403, detail="This account has been suspended")
    if not vendor.password_hash.startswith(f"$2b${BCRYPT_ROUNDS}$"):
        vendor.password_hash = hash_password(form.password)  # older, slower hash: upgrade it once
        db.commit()
    return {"access_token": make_token(vendor), "token_type": "bearer"}


@app.get("/auth/me")
def me(vendor: models.Vendor = Depends(current_vendor)):
    return {
        "id": vendor.id,
        "name": vendor.name,
        "email": vendor.email,
        "shop_name": vendor.shop_name,
        "shop_slug": vendor.shop_slug,
        "role": vendor.role or "vendor",
        "is_approved": bool(vendor.is_approved),
        "plan": vendor.plan or "free",
        "plan_request": bool(vendor.plan_request),
    }


@app.patch("/auth/me")
def update_profile(
    data: ProfileIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    # the shop link (slug) stays the same so links already shared keep working
    if data.shop_slug is not None:
        slug = make_slug(data.shop_slug)
        if not slug:
            raise HTTPException(status_code=400, detail="Shop link cannot be empty")
        taken = db.query(models.Vendor).filter(
            models.Vendor.shop_slug == slug, models.Vendor.id != vendor.id
        ).first()
        if taken:
            raise HTTPException(status_code=400, detail="This link is already taken")
        vendor.shop_slug = slug
    vendor.name, vendor.shop_name = data.name, data.shop_name
    db.commit()
    return {"name": vendor.name, "shop_name": vendor.shop_name, "shop_slug": vendor.shop_slug}


@app.post("/auth/password")
def change_password(
    data: PasswordIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current, vendor.password_hash):
        raise HTTPException(status_code=400, detail="Current password is wrong")
    vendor.password_hash = hash_password(data.new)
    vendor.token_version = (vendor.token_version or 0) + 1  # logs out every other device
    db.commit()
    return {"status": "changed", "access_token": make_token(vendor)}  # keeps this device logged in


class ThreadDeleteIn(BaseModel):
    channel: str
    thread: str


@app.post("/messages/delete-thread")
def delete_thread(
    data: ThreadDeleteIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    """Delete one customer chat. Orders made from it are kept (their message link is cleared)."""
    rows = [
        m
        for m in db.query(models.Message).filter_by(vendor_id=vendor.id, channel=data.channel).all()
        if (m.chat_token or m.customer_contact or m.customer_name) == data.thread
    ]
    ids = [m.id for m in rows]
    if ids:
        db.query(models.Order).filter(models.Order.message_id.in_(ids)).update(
            {"message_id": None}, synchronize_session=False
        )
    for m in rows:
        db.delete(m)
    db.commit()
    return {"deleted": len(rows)}


# ---------- Routes: products and variants (Feature 2) ----------
@app.get("/products")
def list_products(
    vendor: models.Vendor = Depends(current_vendor), db: Session = Depends(get_db)
):
    items = db.query(models.Product).filter_by(vendor_id=vendor.id).all()
    return [product_out(p) for p in items]


@app.post("/products", status_code=201)
def create_product(
    data: ProductIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    check_product(db, vendor, data)
    check_plan_limit(db, vendor)
    p = models.Product(
        vendor_id=vendor.id,
        title=data.title,
        description=data.description,
        price=data.price,
        image_url=data.image_url,
        low_stock_level=data.low_stock_level,
        variants=[models.Variant(**v.model_dump(exclude={"id"})) for v in data.variants],
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return product_out(p)


@app.post("/products/import", status_code=201)
async def import_products(
    file: UploadFile,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    """CSV columns: title, price, size, colour, stock. One row per size/colour; same title = same product."""
    raw = (await file.read(1_000_001)).decode("utf-8-sig", errors="replace")
    if len(raw) > 1_000_000:
        raise HTTPException(status_code=400, detail="CSV must be under 1 MB")
    groups: dict = {}  # same_name(title) -> product being built; rows with the same name join one product
    for r in list(csv.DictReader(io.StringIO(raw)))[:500]:
        title = " ".join((r.get("title") or "").split())
        if not title:
            continue
        try:
            price, stock = float(r.get("price") or 0), int(r.get("stock") or 0)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Price and stock must be numbers (product '{title}')")
        if not math.isfinite(price):
            raise HTTPException(status_code=400, detail=f"Price must be a number (product '{title}')")
        g = groups.setdefault(same_name(title), {"title": title, "spellings": set(), "prices": [], "variants": {}})
        g["spellings"].add(title)
        g["prices"].append(max(price, 0))
        size, colour = (r.get("size") or "").strip(), (r.get("colour") or "").strip()
        key = (same_name(size), same_name(colour))
        if key in g["variants"]:
            g["variants"][key].stock += max(stock, 0)
            g.setdefault("repeats", set()).add(f"{size or '-'} / {colour or '-'}")
        else:
            g["variants"][key] = models.Variant(size=size, colour=colour, stock=max(stock, 0))
    if not groups:
        raise HTTPException(status_code=400, detail="No products found. Columns: title, price, size, colour, stock")

    have = {same_name(p.title): p.title for p in db.query(models.Product).filter_by(vendor_id=vendor.id)}
    warnings, imported = [], 0
    alike: dict = {}  # looks_alike(name) -> first spelling seen, across the shop's products and this file
    for t in [*have.values(), *(g["title"] for g in groups.values())]:
        first = alike.setdefault(looks_alike(t), t)
        if same_name(first) != same_name(t):
            warnings.append(f"'{t}' looks like '{first}'; they were kept as separate products. "
                            "If they are the same item, keep one and add the other's sizes to it.")
    check_plan_limit(db, vendor, sum(1 for k in groups if k not in have))
    for key, g in groups.items():
        t = g["title"]
        if key in have:
            warnings.append(f"Skipped '{t}': you already have '{have[key]}'. Edit it on the Products page to change sizes or stock.")
            continue
        if len(g["spellings"]) > 1:
            others = ", ".join(f"'{s}'" for s in sorted(g["spellings"] - {t}))
            warnings.append(f"{others} treated as '{t}' (same name, different capitals or spaces).")
        if len(set(g["prices"])) > 1:
            warnings.append(f"'{t}' has different prices ({', '.join(f'{p:g}' for p in dict.fromkeys(g['prices']))}); used {g['prices'][0]:g}.")
        for v in sorted(g.get("repeats", ())):
            warnings.append(f"'{t}' {v} is listed more than once; the stock was added together.")
        db.add(models.Product(vendor_id=vendor.id, title=t, price=g["prices"][0], variants=list(g["variants"].values())))
        imported += 1
    db.commit()
    return {"imported": imported, "warnings": warnings}


@app.put("/products/{product_id}")
def update_product(
    product_id: int,
    data: ProductIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    p = own_product(db, vendor, product_id)
    check_product(db, vendor, data, skip_id=p.id)
    p.title = data.title
    p.description = data.description
    p.price = data.price
    p.image_url = data.image_url
    p.low_stock_level = data.low_stock_level
    old = {v.id: v for v in p.variants}
    new = []
    for v in data.variants:
        row = old.get(v.id) or models.Variant()
        row.size, row.colour, row.stock = v.size, v.colour, v.stock
        new.append(row)
    p.variants = new
    db.commit()
    db.refresh(p)
    return product_out(p)


@app.delete("/products/{product_id}", status_code=204)
def delete_product(
    product_id: int,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    p = own_product(db, vendor, product_id)
    db.delete(p)
    db.commit()


# ---------- Routes: public shop (Feature 3) ----------
_hits: dict = {}


def rate_limit(request: Request, limit: int = 10, window: int = 60):
    """shortcut: in-memory per-IP counter, resets on restart and is per process; use Redis if scaled out."""
    ip = request.client.host if request.client else "?"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and ip in ("127.0.0.1", "::1"):
        # only a proxy on this machine (ngrok) is trusted, and only for the address it added last;
        # earlier entries are written by the sender and can be faked
        ip = forwarded.split(",")[-1].strip()
    now = time.time()
    for k in [k for k, t in _hits.items() if now - t[-1] >= window]:
        del _hits[k]  # forget visitors with no recent messages, so the dict cannot grow forever
    recent = [t for t in _hits.get(ip, []) if now - t < window]
    if len(recent) >= limit:
        raise HTTPException(status_code=429, detail="Too many messages. Please wait a minute.")
    _hits[ip] = recent + [now]

@app.get("/shops/{slug}")
def public_shop(slug: str, db: Session = Depends(get_db)):
    vendor = db.query(models.Vendor).filter_by(shop_slug=slug).first()
    if vendor is None or vendor.is_active is False or not vendor.is_approved:
        raise HTTPException(status_code=404, detail="Shop not found")
    products = db.query(models.Product).filter_by(vendor_id=vendor.id).all()
    return {
        "shop_name": vendor.shop_name,
        "shop_slug": vendor.shop_slug,
        "products": [
            {
                "id": p.id,
                "title": p.title,
                "description": p.description,
                "price": p.price,
                "image_url": p.image_url,
                "variants": [
                    {"id": v.id, "size": v.size, "colour": v.colour}
                    for v in p.variants
                    if v.stock > 0
                ],
            }
            for p in products
        ],
    }


@app.post("/shops/{slug}/messages", status_code=201)
def customer_message(
    slug: str,
    data: CustomerMessageIn,
    request: Request,
    db: Session = Depends(get_db),
):
    rate_limit(request)
    vendor = db.query(models.Vendor).filter_by(shop_slug=slug).first()
    if vendor is None or vendor.is_active is False or not vendor.is_approved:
        raise HTTPException(status_code=404, detail="Shop not found")
    if data.product_id is not None:
        product = db.get(models.Product, data.product_id)
        if product is None or product.vendor_id != vendor.id:
            raise HTTPException(status_code=400, detail="Invalid product")
    msg = models.Message(
        vendor_id=vendor.id,
        product_id=data.product_id,
        customer_name=data.customer_name,
        customer_contact=data.customer_contact,
        text=data.text,
        channel="shop",
        direction="in",
        chat_token=data.chat_token,
    )
    db.add(msg)
    db.commit()
    return {"status": "sent"}


@app.get("/shops/{slug}/chat/{token}")
def customer_chat(slug: str, token: str, db: Session = Depends(get_db)):
    """A shop customer reads their own conversation; the random token is the only key."""
    vendor = db.query(models.Vendor).filter_by(shop_slug=slug).first()
    if vendor is None or vendor.is_active is False or not vendor.is_approved or len(token) < 16:
        raise HTTPException(status_code=404, detail="Shop not found")
    rows = (
        db.query(models.Message)
        .filter_by(vendor_id=vendor.id, chat_token=token)
        .order_by(models.Message.id)
        .all()
    )
    return [{"direction": m.direction, "text": m.text,
             "created_at": m.created_at.isoformat() if m.created_at else None} for m in rows]


# ---------- Routes: inbox and orders (Feature 4) ----------
@app.get("/messages")
def list_messages(
    vendor: models.Vendor = Depends(current_vendor), db: Session = Depends(get_db)
):
    items = (
        db.query(models.Message)
        .filter_by(vendor_id=vendor.id)
        .order_by(models.Message.id.desc())
        .limit(500)  # shortcut: newest 500 only, add paging when a shop outgrows it
        .all()
    )
    return [message_out(m) for m in items]


@app.post("/messages/simulate", status_code=201)
def simulate_message(
    data: SimMessageIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    if data.channel not in CHANNELS:
        raise HTTPException(status_code=400, detail="Invalid channel")
    if data.product_id is not None:
        own_product(db, vendor, data.product_id)
    m = models.Message(
        vendor_id=vendor.id,
        product_id=data.product_id,
        customer_name=data.customer_name,
        text=data.text,
        channel=data.channel,
        direction="in",
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return message_out(m)


@app.post("/messages/{message_id}/reply", status_code=201)
def reply_message(
    message_id: int,
    data: ReplyIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    src = db.get(models.Message, message_id)
    if src is None or src.vendor_id != vendor.id:
        raise HTTPException(status_code=404, detail="Message not found")
    if src.channel == "facebook" and src.customer_contact and src.page_id:
        meta.send_facebook_reply(db, src.page_id, src.customer_contact, data.text)
    m = models.Message(
        vendor_id=vendor.id,
        product_id=src.product_id,
        customer_name=src.customer_name,
        customer_contact=src.customer_contact,
        channel=src.channel,
        page_id=src.page_id,
        chat_token=src.chat_token,
        direction="out",
        text=data.text,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return message_out(m)


@app.get("/orders")
def list_orders(
    vendor: models.Vendor = Depends(current_vendor), db: Session = Depends(get_db)
):
    items = (
        db.query(models.Order)
        .filter_by(vendor_id=vendor.id)
        .order_by(models.Order.id.desc())
        .limit(300)
        .all()
    )
    return [order_out(o) for o in items]


@app.post("/orders", status_code=201)
def create_order(
    data: OrderIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    msg = db.get(models.Message, data.message_id)
    if msg is None or msg.vendor_id != vendor.id or msg.direction != "in":
        raise HTTPException(status_code=404, detail="Message not found")
    variant = db.get(models.Variant, data.variant_id)
    if variant is None or variant.product.vendor_id != vendor.id:
        raise HTTPException(status_code=404, detail="Variant not found")
    # check and decrease in one statement, so two orders at the same moment cannot both take the last piece
    taken = (
        db.query(models.Variant)
        .filter(models.Variant.id == variant.id, models.Variant.stock >= data.quantity)
        .update({models.Variant.stock: models.Variant.stock - data.quantity})
    )
    if not taken:
        db.refresh(variant)
        raise HTTPException(status_code=400, detail=f"Only {variant.stock} in stock")
    order = models.Order(
        vendor_id=vendor.id,
        message_id=msg.id,
        variant_id=variant.id,
        customer_name=msg.customer_name,
        customer_contact=data.phone or msg.customer_contact,
        address=data.address,
        product_id=variant.product_id,
        product_title=variant.product.title,
        variant_label=f"{variant.size or '-'} / {variant.colour or '-'}",
        quantity=data.quantity,
        unit_price=variant.product.price,
        status="Pending",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order_out(order)


@app.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    data: StatusIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    if data.status not in ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status")
    order = db.get(models.Order, order_id)
    if order is None or order.vendor_id != vendor.id:
        raise HTTPException(status_code=404, detail="Order not found")
    if data.status == order.status:
        return order_out(order)
    if data.status not in TRANSITIONS.get(order.status, []):
        raise HTTPException(
            status_code=400, detail=f"A {order.status} order cannot become {data.status}"
        )
    if data.status in ("Returned", "Cancelled"):
        # claim the restore in one statement, so two requests at once cannot restore the stock twice
        claimed = (
            db.query(models.Order)
            .filter(models.Order.id == order.id, models.Order.stock_restored.is_not(True))
            .update({models.Order.stock_restored: True})
        )
        if claimed and order.variant_id:
            db.query(models.Variant).filter(models.Variant.id == order.variant_id).update(
                {models.Variant.stock: models.Variant.stock + order.quantity}
            )
    order.status = data.status
    db.commit()
    db.refresh(order)
    return order_out(order)


@app.patch("/orders/{order_id}/tracking")
def set_tracking(
    order_id: int,
    data: TrackingIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    order = db.get(models.Order, order_id)
    if order is None or order.vendor_id != vendor.id:
        raise HTTPException(status_code=404, detail="Order not found")
    order.courier, order.tracking_number = data.courier, data.tracking_number
    db.commit()
    return order_out(order)


# ---------- Routes: dashboard and analytics (Feature 5) ----------
@app.get("/dashboard/summary")
def dashboard_summary(
    vendor: models.Vendor = Depends(current_vendor), db: Session = Depends(get_db)
):
    return analytics.build_dashboard(db, vendor)


# ---------- Routes: platform admin ----------
class ActiveIn(BaseModel):
    is_active: bool


@app.get("/admin/overview")
def admin_overview(
    admin_user: models.Vendor = Depends(current_admin), db: Session = Depends(get_db)
):
    return admin.build_overview(db)


@app.get("/admin/vendors")
def admin_vendors(
    search: str = "",
    admin_user: models.Vendor = Depends(current_admin),
    db: Session = Depends(get_db),
):
    return admin.build_vendor_rows(db, search)


@app.post("/plan/request")
def request_upgrade(vendor: models.Vendor = Depends(current_vendor), db: Session = Depends(get_db)):
    vendor.plan_request = True
    db.commit()
    return {"plan_request": True}


class PlanIn(BaseModel):
    plan: str


@app.patch("/admin/vendors/{vendor_id}/plan")
def admin_set_plan(
    vendor_id: int,
    data: PlanIn,
    admin_user: models.Vendor = Depends(current_admin),
    db: Session = Depends(get_db),
):
    target = db.get(models.Vendor, vendor_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Vendor not found")
    if data.plan not in ("free", "standard"):
        raise HTTPException(status_code=400, detail="Plan must be free or standard")
    target.plan = data.plan
    target.plan_request = False
    db.commit()
    return {"id": target.id, "plan": target.plan}


class ApprovedIn(BaseModel):
    is_approved: bool


@app.patch("/admin/vendors/{vendor_id}/approved")
def admin_set_approved(
    vendor_id: int,
    data: ApprovedIn,
    admin_user: models.Vendor = Depends(current_admin),
    db: Session = Depends(get_db),
):
    target = db.get(models.Vendor, vendor_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Vendor not found")
    target.is_approved = data.is_approved
    db.commit()
    return {"id": target.id, "is_approved": target.is_approved}


@app.get("/admin/vendors/{vendor_id}/products")
def admin_vendor_products(
    vendor_id: int,
    admin_user: models.Vendor = Depends(current_admin),
    db: Session = Depends(get_db),
):
    if db.get(models.Vendor, vendor_id) is None:
        raise HTTPException(status_code=404, detail="Vendor not found")
    items = db.query(models.Product).filter_by(vendor_id=vendor_id).all()
    return [product_out(p) for p in items]


@app.patch("/admin/vendors/{vendor_id}/active")
def admin_set_active(
    vendor_id: int,
    data: ActiveIn,
    admin_user: models.Vendor = Depends(current_admin),
    db: Session = Depends(get_db),
):
    target = db.get(models.Vendor, vendor_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Vendor not found")
    if target.role == "admin":
        raise HTTPException(status_code=400, detail="Admin accounts cannot be suspended")
    target.is_active = data.is_active
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


# ---------- Routes: connect Facebook pages (Meta) ----------
@app.post("/channels/facebook", status_code=201)
def connect_facebook(
    data: ConnectIn,
    vendor: models.Vendor = Depends(current_vendor),
    db: Session = Depends(get_db),
):
    meta.check_page(data.page_id, data.access_token)
    acct = db.query(models.ChannelAccount).filter_by(page_id=data.page_id).first()
    if acct and acct.vendor_id != vendor.id:
        raise HTTPException(status_code=409, detail="This Page is already connected to another shop")
    if acct:
        acct.vendor_id = vendor.id
        acct.access_token = data.access_token
    else:
        db.add(
            models.ChannelAccount(
                vendor_id=vendor.id, page_id=data.page_id, access_token=data.access_token
            )
        )
    db.commit()
    return {"status": "connected"}

# ---------- Routes: product photo upload ----------
@app.post("/uploads", status_code=201)
async def upload_image(file: UploadFile, vendor: models.Vendor = Depends(current_vendor)):
    ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}.get(file.content_type)
    if ext is None:
        raise HTTPException(status_code=400, detail="Use a JPG, PNG or WebP photo")
    data = await file.read()
    if len(data) > 2_000_000:
        raise HTTPException(status_code=400, detail="Photo must be under 2 MB")
    name = f"{secrets.token_hex(8)}{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return {"url": f"/uploads/{name}"}
