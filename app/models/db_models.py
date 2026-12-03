from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    idp_user_id = Column(String(64), unique=True, nullable=True, index=True)
    first_name = Column(String(100), nullable=False, default="")
    middle_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=False, default="")
    mobile = Column(String(30), unique=True, nullable=False, index=True)
    mobile_verified = Column(Boolean, default=False)
    email = Column(String(255), unique=True, nullable=True, index=True)
    email_verified = Column(Boolean, default=False)
    whatsapp = Column(String(30), nullable=True)
    whatsapp_verified = Column(Boolean, default=False)
    aadhar_verified = Column(Boolean, default=False)
    agent_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    is_subscription_active = Column(Boolean, default=False)

    # Auth & platform metadata
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="user", index=True)  # user | agent | admin
    coin_balance = Column(Integer, default=50)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # Indexed fields for fast matchmaking search
    gender = Column(String(20), nullable=True, index=True)
    date_of_birth = Column(String(30), nullable=True)
    marital_status = Column(String(40), nullable=True, index=True)
    city = Column(String(100), nullable=True, index=True)
    state = Column(String(100), nullable=True, index=True)
    country = Column(String(100), nullable=True, index=True)
    religion = Column(String(80), nullable=True, index=True)
    caste = Column(String(100), nullable=True, index=True)
    highest_qualification = Column(String(120), nullable=True)
    occupation = Column(String(120), nullable=True)
    annual_income = Column(Integer, nullable=True)
    height_mm = Column(Integer, nullable=True)
    bio = Column(Text, nullable=True)

    # Full Flutter-compatible JSON sections (camelCase dicts/lists)
    personal_details = Column(JSON, nullable=True)
    address_details = Column(JSON, nullable=True)
    physique_details = Column(JSON, nullable=True)
    family_data = Column(JSON, nullable=True)
    education_data = Column(JSON, nullable=True)
    profession_details = Column(JSON, nullable=True)
    horoscope_details = Column(JSON, nullable=True)
    culture_details = Column(JSON, nullable=True)
    religion_data = Column(JSON, nullable=True)
    habit_details = Column(JSON, nullable=True)
    social_media_details = Column(JSON, nullable=True)
    image_details = Column(JSON, nullable=True)
    video_details = Column(JSON, nullable=True)
    match_preferences = Column(JSON, nullable=True)
    restriction_preferences = Column(JSON, nullable=True)
    subscription_details = Column(JSON, nullable=True)
    user_control_details = Column(JSON, nullable=True)
    admin_control_details = Column(JSON, nullable=True)

    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="profile")


class OtpCode(Base):
    __tablename__ = "otp_codes"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(30), nullable=False, index=True)
    code = Column(String(10), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ConnectionRequest(Base):
    __tablename__ = "connection_requests"
    __table_args__ = (UniqueConstraint("sender_id", "receiver_id", name="uq_connection_pair"),)

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    receiver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(20), default="pending", index=True)  # pending | accepted | rejected
    message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Shortlist(Base):
    __tablename__ = "shortlists"
    __table_args__ = (UniqueConstraint("user_id", "target_user_id", name="uq_shortlist_pair"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class BlockedUser(Base):
    __tablename__ = "blocked_users"
    __table_args__ = (UniqueConstraint("user_id", "blocked_user_id", name="uq_block_pair"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    blocked_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    reason = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(150), nullable=False)
    body = Column(Text, nullable=False)
    notif_type = Column(String(40), default="info")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class CoinPackage(Base):
    __tablename__ = "coin_packages"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    coins = Column(Integer, nullable=False)
    bonus_coins = Column(Integer, default=0)
    price_inr = Column(Integer, nullable=False)
    badge = Column(String(50), nullable=True)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)


class CoinTransaction(Base):
    __tablename__ = "coin_transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)
    tx_type = Column(String(40), nullable=False)  # purchase | unlock_contact | bonus | admin_adjust
    description = Column(String(255), nullable=False)
    target_user_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ContactUnlock(Base):
    __tablename__ = "contact_unlocks"
    __table_args__ = (UniqueConstraint("user_id", "target_user_id", name="uq_unlock_pair"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AdminQuery(Base):
    __tablename__ = "admin_queries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(180), nullable=False)
    category = Column(String(60), default="general")  # support | report | verification | billing
    message = Column(Text, nullable=False)
    status = Column(String(30), default="open", index=True)  # open | in_progress | resolved
    admin_reply = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
