from typing import Any, List, Optional
from pydantic import BaseModel, Field


# ---------- Auth Schemas ----------
class RegisterRequest(BaseModel):
    firstName: str
    middleName: Optional[str] = None
    lastName: str = ""
    mobile: str
    email: Optional[str] = None
    password: str
    gender: Optional[str] = None
    dateOfBirth: Optional[str] = None
    religion: Optional[str] = None
    city: Optional[str] = None


class LoginRequest(BaseModel):
    phone: Optional[str] = None
    email: Optional[str] = None
    username: Optional[str] = None
    password: str


class SendOtpRequest(BaseModel):
    phone: str


class VerifyOtpRequest(BaseModel):
    phone: str
    otp: str
    password: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    refreshToken: str


class ResetPasswordRequest(BaseModel):
    phone: str
    otp: str
    newPassword: str


class ChangePasswordRequest(BaseModel):
    currentPassword: str
    newPassword: str


# ---------- UserModel (1-to-1 with Flutter UserModel) ----------
class UserOut(BaseModel):
    id: int
    idpUserId: Optional[str] = None
    firstName: str
    middleName: Optional[str] = None
    lastName: str
    mobile: str
    mobileVerified: bool = False
    email: Optional[str] = None
    emailVerified: bool = False
    whatsapp: Optional[str] = None
    whatsappVerified: bool = False
    aadharVerified: bool = False
    agentVerified: bool = False
    isActive: bool = True
    isSubscriptionActive: bool = False
    role: str = "user"
    coinBalance: int = 50


class UserCreateUpdate(BaseModel):
    firstName: Optional[str] = None
    middleName: Optional[str] = None
    lastName: Optional[str] = None
    mobile: Optional[str] = None
    mobileVerified: Optional[bool] = None
    email: Optional[str] = None
    emailVerified: Optional[bool] = None
    whatsapp: Optional[str] = None
    whatsappVerified: Optional[bool] = None
    aadharVerified: Optional[bool] = None
    agentVerified: Optional[bool] = None
    isActive: Optional[bool] = None
    isSubscriptionActive: Optional[bool] = None


# ---------- Social & Matchmaking ----------
class ConnectionRequestCreate(BaseModel):
    receiverId: int
    message: Optional[str] = None


class ConnectionRequestRespond(BaseModel):
    status: str  # accepted | rejected


class BlockUserCreate(BaseModel):
    blockedUserId: int
    reason: Optional[str] = None


class PurchaseCoinsRequest(BaseModel):
    packageId: int


class UnlockContactRequest(BaseModel):
    targetUserId: int


class AdminQueryCreate(BaseModel):
    subject: str
    category: str = "general"
    message: str


class AdminQueryReply(BaseModel):
    status: str = "resolved"
    adminReply: str


class AdminUserVerifyUpdate(BaseModel):
    aadharVerified: Optional[bool] = None
    agentVerified: Optional[bool] = None
    isActive: Optional[bool] = None
    isSubscriptionActive: Optional[bool] = None
    coinBalance: Optional[int] = None
    role: Optional[str] = None


class CoinPackageCreate(BaseModel):
    name: str
    coins: int
    bonusCoins: int = 0
    priceInr: int
    badge: Optional[str] = None
    description: Optional[str] = None
    isActive: bool = True


def serialize_user(user: Any) -> dict:
    return {
        "id": user.id,
        "idpUserId": user.idp_user_id or f"em-{user.id}",
        "firstName": user.first_name or "",
        "middleName": user.middle_name,
        "lastName": user.last_name or "",
        "mobile": user.mobile,
        "mobileVerified": bool(user.mobile_verified),
        "email": user.email,
        "emailVerified": bool(user.email_verified),
        "whatsapp": user.whatsapp,
        "whatsappVerified": bool(user.whatsapp_verified),
        "aadharVerified": bool(user.aadhar_verified),
        "agentVerified": bool(user.agent_verified),
        "isActive": bool(user.is_active),
        "isSubscriptionActive": bool(user.is_subscription_active),
        "role": user.role or "user",
        "coinBalance": user.coin_balance if user.coin_balance is not None else 0,
    }
