from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..audit import audit
from ..database import get_db
from ..models import User
from ..schemas import LoginRequest, RegisterRequest
from ..security import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active}


@router.post("/register", status_code=201, summary="Create a candidate account")
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email = str(body.email).strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="A user with this email already exists")

    user = User(
        email=email,
        full_name=body.full_name.strip(),
        password_hash=hash_password(body.password),
        role="candidate",
    )
    db.add(user)
    try:
        db.flush()
        audit(db, "account_registered", user.id, None, {"role": "candidate"}, request)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A user with this email already exists")

    return user_out(user)


@router.post("/login", summary="Log in with email + password and receive a JWT")
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not user or not verify_password(body.password, user.password_hash):
        audit(db, "login_failed", None, None, {"email": body.email[:255]}, request, commit=True)
        raise HTTPException(401, "Incorrect email or password")
    if not user.is_active:
        raise HTTPException(403, "Account is deactivated")
    audit(db, "login", user.id, None, {}, request, commit=True)
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": user_out(user)}


@router.get("/me", summary="Current user")
def me(user: User = Depends(get_current_user)):
    return user_out(user)
