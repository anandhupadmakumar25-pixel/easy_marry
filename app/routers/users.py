from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid
from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import hash_password
from app.models.db_models import User, UserProfile
from app.schemas.schemas import UserCreateUpdate, serialize_user

router = APIRouter(prefix="/api/users", tags=["Users & Profile Sections"])
settings = get_settings()


def _get_user_and_profile(db: Session, user_id: int) -> tuple[User, UserProfile]:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        profile = UserProfile(user_id=user_id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return user, profile


# ---------- Core User CRUD (Matches Flutter UserRepository) ----------
@router.post("")
def create_user(payload: UserCreateUpdate, db: Session = Depends(get_db)):
    if not payload.mobile:
        raise HTTPException(status_code=400, detail="mobile is required")
    existing = db.query(User).filter(User.mobile == payload.mobile).first()
    if existing:
        return serialize_user(existing)
    user = User(
        first_name=payload.firstName or "",
        middle_name=payload.middleName,
        last_name=payload.lastName or "",
        mobile=payload.mobile,
        mobile_verified=bool(payload.mobileVerified),
        email=payload.email,
        email_verified=bool(payload.emailVerified),
        whatsapp=payload.whatsapp,
        whatsapp_verified=bool(payload.whatsappVerified),
        password_hash=hash_password("Temp@123"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.add(UserProfile(user_id=user.id))
    db.commit()
    return serialize_user(user)


@router.get("/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db)):
    user, _ = _get_user_and_profile(db, user_id)
    return serialize_user(user)


@router.put("/{user_id}")
def update_user(user_id: int, payload: UserCreateUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    user, _ = _get_user_and_profile(db, user_id)
    field_map = {
        "firstName": "first_name",
        "middleName": "middle_name",
        "lastName": "last_name",
        "mobile": "mobile",
        "mobileVerified": "mobile_verified",
        "email": "email",
        "emailVerified": "email_verified",
        "whatsapp": "whatsapp",
        "whatsappVerified": "whatsapp_verified",
        "aadharVerified": "aadhar_verified",
        "agentVerified": "agent_verified",
        "isActive": "is_active",
        "isSubscriptionActive": "is_subscription_active",
    }
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        if k in field_map:
            setattr(user, field_map[k], v)
    db.commit()
    db.refresh(user)
    return serialize_user(user)


# ---------- Generic Section Handler matching all Flutter Repositories ----------
SECTION_CONFIG = {
    "personal": ("personal_details", "personalDetails"),
    "address": ("address_details", "addressDetails"),
    "physique": ("physique_details", "physiqueDetails"),
    "habit": ("habit_details", "habitDetails"),
    "horoscope": ("horoscope_details", "horoscopeDetails"),
    "culture": ("culture_details", "cultureDetails"),
    "social": ("social_media_details", "socialMediaDetails"),
    "image": ("image_details", "imageDetails"),
    "video": ("video_details", "videoDetails"),
    "subscription": ("subscription_details", "subscriptionDetails"),
    "profession": ("profession_details", "professionDetails"),
    "control/user": ("user_control_details", "userControlDetails"),
    "control/admin": ("admin_control_details", "adminControlDetails"),
}


def _sync_indexed_fields(profile: UserProfile, section: str, payload: dict):
    if section == "personal":
        d = payload.get("personalDetails") or {}
        if d.get("gender"):
            profile.gender = d["gender"]
        if d.get("dateOfBirth"):
            profile.date_of_birth = d["dateOfBirth"]
        if d.get("maritalStatus"):
            profile.marital_status = d["maritalStatus"]
    elif section == "address":
        items = payload.get("addressDetails") or []
        if items and isinstance(items, list):
            first = items[0]
            profile.city = first.get("city") or profile.city
            profile.state = first.get("state") or profile.state
            profile.country = first.get("country") or profile.country
    elif section == "physique":
        d = payload.get("physiqueDetails") or {}
        if d.get("heightInMillimeter"):
            profile.height_mm = d["heightInMillimeter"]
    elif section == "religion":
        if payload.get("religion"):
            profile.religion = payload["religion"]
        if payload.get("caste"):
            profile.caste = payload["caste"]
    elif section == "education":
        if payload.get("highestQualification"):
            profile.highest_qualification = payload["highestQualification"]
    elif section == "profession":
        items = payload.get("professionDetails") or []
        if items and isinstance(items, list):
            first = items[0]
            profile.occupation = first.get("designation") or profile.occupation
            if first.get("annualIncome") is not None:
                profile.annual_income = first["annualIncome"]


@router.get("/{user_id}/full-profile")
def get_full_profile(user_id: int, db: Session = Depends(get_db)):
    user, profile = _get_user_and_profile(db, user_id)
    return {
        "user": serialize_user(user),
        "bio": profile.bio,
        "personalDetails": profile.personal_details or {},
        "addressDetails": profile.address_details or [],
        "physiqueDetails": profile.physique_details or {},
        "family": profile.family_data or {},
        "education": profile.education_data or {},
        "professionDetails": profile.profession_details or [],
        "horoscopeDetails": profile.horoscope_details or {},
        "cultureDetails": profile.culture_details or {},
        "religion": profile.religion_data or {},
        "habitDetails": profile.habit_details or {},
        "socialMediaDetails": profile.social_media_details or [],
        "imageDetails": profile.image_details or [],
        "videoDetails": profile.video_details or [],
        "matchPreferences": profile.match_preferences or {},
        "restrictionPreferences": profile.restriction_preferences or {},
        "subscriptionDetails": profile.subscription_details or [],
        "userControlDetails": profile.user_control_details or {},
        "adminControlDetails": profile.admin_control_details or {},
    }


@router.put("/{user_id}/bio")
def update_bio(user_id: int, payload: dict = Body(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    _, profile = _get_user_and_profile(db, user_id)
    profile.bio = payload.get("bio", "")
    db.commit()
    return {"userId": user_id, "bio": profile.bio}


@router.post("/{user_id}/upload-image")
async def upload_profile_image(
    user_id: int,
    file: UploadFile = File(...),
    isProfileImage: bool = True,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    _, profile = _get_user_and_profile(db, user_id)
    upload_dir = Path(settings.UPLOAD_DIR) / str(user_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "photo.jpg").suffix or ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    dest = upload_dir / filename
    content = await file.read()
    dest.write_bytes(content)

    url_path = f"/uploads/{user_id}/{filename}"
    existing = list(profile.image_details or [])
    if isProfileImage:
        for img in existing:
            img["isProfileImage"] = False
    existing.append(
        {
            "size": len(content),
            "name": file.filename or filename,
            "path": url_path,
            "isProfileImage": isProfileImage,
            "isInReview": False,
            "isApproved": True,
            "uploadedDate": datetime.now(timezone.utc).isoformat(),
        }
    )
    profile.image_details = existing
    db.commit()
    return {"userId": user_id, "imageDetails": existing}


# Special multi-key models: family, education, religion, preference
@router.get("/{user_id}/family")
def get_family(user_id: int, db: Session = Depends(get_db)):
    _, p = _get_user_and_profile(db, user_id)
    data = p.family_data or {}
    return {"userId": user_id, **data}


@router.post("/{user_id}/family")
@router.put("/{user_id}/family")
def upsert_family(user_id: int, payload: dict = Body(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    _, p = _get_user_and_profile(db, user_id)
    payload.pop("userId", None)
    p.family_data = payload
    db.commit()
    return {"userId": user_id, **payload}


@router.get("/{user_id}/education")
def get_education(user_id: int, db: Session = Depends(get_db)):
    _, p = _get_user_and_profile(db, user_id)
    data = p.education_data or {}
    return {"userId": user_id, **data}


@router.post("/{user_id}/education")
@router.put("/{user_id}/education")
def upsert_education(user_id: int, payload: dict = Body(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    _, p = _get_user_and_profile(db, user_id)
    _sync_indexed_fields(p, "education", payload)
    payload.pop("userId", None)
    p.education_data = payload
    db.commit()
    return {"userId": user_id, **payload}


@router.get("/{user_id}/religion")
def get_religion(user_id: int, db: Session = Depends(get_db)):
    _, p = _get_user_and_profile(db, user_id)
    data = p.religion_data or {}
    return {"userId": user_id, **data}


@router.post("/{user_id}/religion")
@router.put("/{user_id}/religion")
def upsert_religion(user_id: int, payload: dict = Body(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    _, p = _get_user_and_profile(db, user_id)
    _sync_indexed_fields(p, "religion", payload)
    payload.pop("userId", None)
    p.religion_data = payload
    db.commit()
    return {"userId": user_id, **payload}


@router.get("/{user_id}/preference")
def get_preference(user_id: int, db: Session = Depends(get_db)):
    _, p = _get_user_and_profile(db, user_id)
    return {
        "userId": user_id,
        "matchPreferences": p.match_preferences or {},
        "restrictionPreferences": p.restriction_preferences or {},
    }


@router.post("/{user_id}/preference")
@router.put("/{user_id}/preference")
def upsert_preference(user_id: int, payload: dict = Body(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    _, p = _get_user_and_profile(db, user_id)
    if "matchPreferences" in payload:
        p.match_preferences = payload["matchPreferences"]
    if "restrictionPreferences" in payload:
        p.restriction_preferences = payload["restrictionPreferences"]
    db.commit()
    return {
        "userId": user_id,
        "matchPreferences": p.match_preferences or {},
        "restrictionPreferences": p.restriction_preferences or {},
    }


@router.get("/{user_id}/{section:path}")
def get_section(user_id: int, section: str, db: Session = Depends(get_db)):
    if section not in SECTION_CONFIG:
        raise HTTPException(status_code=404, detail=f"Unknown section: {section}")
    _, profile = _get_user_and_profile(db, user_id)
    col_name, json_key = SECTION_CONFIG[section]
    val = getattr(profile, col_name)
    return {"userId": user_id, json_key: val}


@router.post("/{user_id}/{section:path}")
@router.put("/{user_id}/{section:path}")
def upsert_section(user_id: int, section: str, payload: dict = Body(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if section not in SECTION_CONFIG:
        raise HTTPException(status_code=404, detail=f"Unknown section: {section}")
    _, profile = _get_user_and_profile(db, user_id)
    col_name, json_key = SECTION_CONFIG[section]
    _sync_indexed_fields(profile, section, payload)
    val = payload.get(json_key)
    setattr(profile, col_name, val)
    db.commit()
    return {"userId": user_id, json_key: val}
