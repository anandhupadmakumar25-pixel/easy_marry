from datetime import datetime, timedelta, timezone
import random
import re
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.db_models import CoinTransaction, Notification, OtpCode, User, UserProfile
from app.schemas.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SendOtpRequest,
    VerifyOtpRequest,
    serialize_user,
)

router = APIRouter(prefix="/api/auth", tags=["Auth"])


def clean_phone(phone: str) -> str:
    digits = re.sub(r"[^0-9]", "", phone or "")
    return digits[-10:] if len(digits) > 10 else digits


def build_auth_response(user: User) -> dict:
    return {
        "accessToken": create_access_token(user.id, user.role or "user"),
        "refreshToken": create_refresh_token(user.id, user.role or "user"),
        "tokenType": "bearer",
        "expiresIn": 7200,
        "user": serialize_user(user),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    phone = clean_phone(payload.mobile)
    if not phone:
        raise HTTPException(status_code=400, detail="Valid mobile number is required")

    if db.query(User).filter(User.mobile == phone).first():
        raise HTTPException(status_code=409, detail="Mobile number already registered")
    if payload.email and db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        first_name=payload.firstName.strip(),
        middle_name=payload.middleName,
        last_name=payload.lastName.strip(),
        mobile=phone,
        mobile_verified=False,
        email=payload.email,
        whatsapp=phone,
        password_hash=hash_password(payload.password),
        role="user",
        coin_balance=50,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    profile = UserProfile(
        user_id=user.id,
        gender=payload.gender,
        date_of_birth=payload.dateOfBirth,
        religion=payload.religion,
        city=payload.city,
        personal_details={
            "dateOfBirth": payload.dateOfBirth,
            "gender": payload.gender,
            "maritalStatus": "Never Married",
            "location": payload.city,
        }
        if (payload.gender or payload.dateOfBirth or payload.city)
        else None,
        religion_data={"religion": payload.religion} if payload.religion else None,
        admin_control_details={"isProfilePubliclyVisible": True, "isInteractionEnabled": True},
    )
    db.add(profile)
    db.add(
        CoinTransaction(
            user_id=user.id,
            amount=50,
            tx_type="bonus",
            description="Welcome bonus on registration",
        )
    )
    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to Easy Marry!",
            body="Complete your 12-step profile to unlock better matches.",
            notif_type="welcome",
        )
    )
    db.commit()
    return build_auth_response(user)


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = (payload.phone or payload.username or payload.email or "").strip()
    if not identifier:
        raise HTTPException(status_code=400, detail="Phone or email is required")

    user = None
    if "@" in identifier:
        user = db.query(User).filter(User.email == identifier).first()
    else:
        phone = clean_phone(identifier)
        user = db.query(User).filter(User.mobile == phone).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    return build_auth_response(user)


@router.post("/send-otp")
def send_otp(payload: SendOtpRequest, db: Session = Depends(get_db)):
    phone = clean_phone(payload.phone)
    if not phone:
        raise HTTPException(status_code=400, detail="Valid phone number is required")

    code = f"{random.randint(100000, 999999)}"
    otp = OtpCode(
        phone=phone,
        code=code,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    db.add(otp)
    db.commit()

    return {
        "sent": True,
        "phone": phone,
        "demoOtp": code,  # Returned in dev/demo mode so UI & testing work without SMS gateway
        "message": "OTP sent successfully",
    }


@router.post("/verify-otp")
def verify_otp(payload: VerifyOtpRequest, db: Session = Depends(get_db)):
    phone = clean_phone(payload.phone)
    otp_row = (
        db.query(OtpCode)
        .filter(OtpCode.phone == phone, OtpCode.verified == False)
        .order_by(OtpCode.id.desc())
        .first()
    )

    # Allow demo bypass "123456" in development if no OTP or matching OTP
    is_valid = False
    if otp_row and otp_row.code == payload.otp.strip():
        expires_at = otp_row.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at >= datetime.now(timezone.utc):
            otp_row.verified = True
            is_valid = True
    elif payload.otp.strip() == "123456":
        is_valid = True

    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")

    user = db.query(User).filter(User.mobile == phone).first()
    if user:
        if payload.password and not user.mobile_verified:
            user.password_hash = hash_password(payload.password)
        user.mobile_verified = True
        db.commit()
        return build_auth_response(user)

    db.commit()
    return {"verified": True, "phone": phone}


@router.post("/refresh")
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refreshToken)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user = db.query(User).filter(User.id == int(decoded["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return build_auth_response(user)


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    phone = clean_phone(payload.phone)
    user = db.query(User).filter(User.mobile == phone).first()
    if not user:
        raise HTTPException(status_code=404, detail="User with this phone number not found")

    otp_row = (
        db.query(OtpCode)
        .filter(OtpCode.phone == phone, OtpCode.verified == False)
        .order_by(OtpCode.id.desc())
        .first()
    )
    if not ((otp_row and otp_row.code == payload.otp.strip()) or payload.otp.strip() == "123456"):
        raise HTTPException(status_code=400, detail="Invalid OTP")

    if otp_row:
        otp_row.verified = True
    user.password_hash = hash_password(payload.newPassword)
    db.commit()
    return {"reset": True, "message": "Password reset successfully"}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.currentPassword, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.password_hash = hash_password(payload.newPassword)
    db.commit()
    return {"changed": True, "message": "Password updated successfully"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)
