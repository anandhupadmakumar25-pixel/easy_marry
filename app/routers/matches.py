from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user, get_optional_user
from app.models.db_models import (
    BlockedUser,
    ConnectionRequest,
    ContactUnlock,
    Notification,
    Shortlist,
    User,
    UserProfile,
)
from app.schemas.schemas import (
    BlockUserCreate,
    ConnectionRequestCreate,
    ConnectionRequestRespond,
    serialize_user,
)

router = APIRouter(prefix="/api", tags=["Matches & Interactions"])


def compute_age(dob_str: Optional[str]) -> Optional[int]:
    if not dob_str:
        return None
    try:
        dob = datetime.strptime(dob_str[:10], "%Y-%m-%d").date()
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    except Exception:
        return None


def serialize_match_card(user: User, profile: Optional[UserProfile], viewer_id: Optional[int] = None, db: Optional[Session] = None) -> dict:
    images = (profile.image_details if profile else None) or []
    primary_img = None
    for img in images:
        if img.get("isProfileImage"):
            primary_img = img.get("path")
            break
    if not primary_img and images:
        primary_img = images[0].get("path")

    is_shortlisted = False
    connection_status = None
    is_unlocked = False
    if viewer_id and db:
        is_shortlisted = (
            db.query(Shortlist)
            .filter(Shortlist.user_id == viewer_id, Shortlist.target_user_id == user.id)
            .first()
            is not None
        )
        req = (
            db.query(ConnectionRequest)
            .filter(
                ((ConnectionRequest.sender_id == viewer_id) & (ConnectionRequest.receiver_id == user.id))
                | ((ConnectionRequest.sender_id == user.id) & (ConnectionRequest.receiver_id == viewer_id))
            )
            .first()
        )
        if req:
            connection_status = req.status
        is_unlocked = (
            db.query(ContactUnlock)
            .filter(ContactUnlock.user_id == viewer_id, ContactUnlock.target_user_id == user.id)
            .first()
            is not None
        )

    return {
        "id": user.id,
        "firstName": user.first_name,
        "lastName": user.last_name,
        "fullName": f"{user.first_name} {user.last_name}".strip(),
        "aadharVerified": bool(user.aadhar_verified),
        "agentVerified": bool(user.agent_verified),
        "isSubscriptionActive": bool(user.is_subscription_active),
        "gender": profile.gender if profile else None,
        "age": compute_age(profile.date_of_birth if profile else None),
        "dateOfBirth": profile.date_of_birth if profile else None,
        "maritalStatus": profile.marital_status if profile else None,
        "city": profile.city if profile else None,
        "state": profile.state if profile else None,
        "country": profile.country if profile else None,
        "religion": profile.religion if profile else None,
        "caste": profile.caste if profile else None,
        "highestQualification": profile.highest_qualification if profile else None,
        "occupation": profile.occupation if profile else None,
        "annualIncome": profile.annual_income if profile else None,
        "heightMm": profile.height_mm if profile else None,
        "bio": profile.bio if profile else None,
        "photoUrl": primary_img,
        "images": images,
        "isShortlisted": is_shortlisted,
        "connectionStatus": connection_status,
        "isContactUnlocked": is_unlocked,
    }


@router.get("/matches")
def list_matches(
    gender: Optional[str] = Query(None),
    religion: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    maritalStatus: Optional[str] = Query(None),
    minAge: Optional[int] = Query(None),
    maxAge: Optional[int] = Query(None),
    q: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    blocked_ids = set()
    if current_user:
        blocked_rows = db.query(BlockedUser).filter(
            (BlockedUser.user_id == current_user.id) | (BlockedUser.blocked_user_id == current_user.id)
        ).all()
        for b in blocked_rows:
            blocked_ids.add(b.blocked_user_id)
            blocked_ids.add(b.user_id)
        blocked_ids.add(current_user.id)

    users = (
        db.query(User)
        .options(joinedload(User.profile))
        .filter(User.is_active == True, User.role != "admin")
        .all()
    )

    results = []
    for u in users:
        if u.id in blocked_ids:
            continue
        p = u.profile
        if gender and p and (p.gender or "").lower() != gender.lower():
            continue
        if religion and p and religion.lower() not in (p.religion or "").lower():
            continue
        if city and p and city.lower() not in (p.city or "").lower() and city.lower() not in (p.state or "").lower():
            continue
        if maritalStatus and p and (p.marital_status or "").lower() != maritalStatus.lower():
            continue
        age = compute_age(p.date_of_birth if p else None)
        if minAge is not None and age is not None and age < minAge:
            continue
        if maxAge is not None and age is not None and age > maxAge:
            continue
        if q:
            hay = f"{u.first_name} {u.last_name} {p.city if p else ''} {p.occupation if p else ''} {p.religion if p else ''} {p.caste if p else ''}".lower()
            if q.lower() not in hay:
                continue
        results.append(serialize_match_card(u, p, current_user.id if current_user else None, db))

    return {"items": results, "total": len(results)}


@router.get("/matches/{target_id}")
def get_match_detail(
    target_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).options(joinedload(User.profile)).filter(User.id == target_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Profile not found")

    p = user.profile
    card = serialize_match_card(user, p, current_user.id if current_user else None, db)
    contact_unlocked = card["isContactUnlocked"] or (current_user and current_user.id == user.id) or (current_user and current_user.role == "admin")

    return {
        **card,
        "user": serialize_user(user) if contact_unlocked else None,
        "contact": {
            "mobile": user.mobile if contact_unlocked else f"{user.mobile[:2]}XXXXXX{user.mobile[-2:]}",
            "email": user.email if contact_unlocked else "Unlock contact to view",
            "whatsapp": user.whatsapp if contact_unlocked else None,
            "unlocked": bool(contact_unlocked),
        },
        "personalDetails": p.personal_details if p else {},
        "addressDetails": p.address_details if p else [],
        "physiqueDetails": p.physique_details if p else {},
        "family": p.family_data if p else {},
        "education": p.education_data if p else {},
        "professionDetails": p.profession_details if p else [],
        "horoscopeDetails": p.horoscope_details if p else {},
        "cultureDetails": p.culture_details if p else {},
        "religionDetails": p.religion_data if p else {},
        "habitDetails": p.habit_details if p else {},
    }


# ---------- Shortlist ----------
@router.get("/shortlist")
def get_shortlist(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Shortlist).filter(Shortlist.user_id == current_user.id).all()
    target_ids = [r.target_user_id for r in rows]
    users = db.query(User).options(joinedload(User.profile)).filter(User.id.in_(target_ids)).all() if target_ids else []
    return {"items": [serialize_match_card(u, u.profile, current_user.id, db) for u in users]}


@router.post("/shortlist/{target_id}")
def toggle_shortlist(target_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.query(Shortlist).filter(Shortlist.user_id == current_user.id, Shortlist.target_user_id == target_id).first()
    if existing:
        db.delete(existing)
        db.commit()
        return {"shortlisted": False}
    db.add(Shortlist(user_id=current_user.id, target_user_id=target_id))
    db.commit()
    return {"shortlisted": True}


# ---------- Connection Requests ----------
@router.get("/connections")
def list_connections(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incoming = db.query(ConnectionRequest).filter(ConnectionRequest.receiver_id == current_user.id).order_by(ConnectionRequest.id.desc()).all()
    outgoing = db.query(ConnectionRequest).filter(ConnectionRequest.sender_id == current_user.id).order_by(ConnectionRequest.id.desc()).all()

    def hydrate(req: ConnectionRequest, other_id: int):
        u = db.query(User).options(joinedload(User.profile)).filter(User.id == other_id).first()
        return {
            "id": req.id,
            "status": req.status,
            "message": req.message,
            "createdAt": req.created_at.isoformat() if req.created_at else None,
            "profile": serialize_match_card(u, u.profile, current_user.id, db) if u else None,
        }

    return {
        "incoming": [hydrate(r, r.sender_id) for r in incoming],
        "outgoing": [hydrate(r, r.receiver_id) for r in outgoing],
    }


@router.post("/connections")
def send_connection(payload: ConnectionRequestCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.receiverId == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot connect with yourself")
    existing = (
        db.query(ConnectionRequest)
        .filter(ConnectionRequest.sender_id == current_user.id, ConnectionRequest.receiver_id == payload.receiverId)
        .first()
    )
    if existing:
        return {"id": existing.id, "status": existing.status}

    req = ConnectionRequest(
        sender_id=current_user.id,
        receiver_id=payload.receiverId,
        status="pending",
        message=payload.message or "Interested in connecting with you.",
    )
    db.add(req)
    db.add(
        Notification(
            user_id=payload.receiverId,
            title="New Interest Received",
            body=f"{current_user.first_name} {current_user.last_name} sent you a connection request.",
            notif_type="request",
        )
    )
    db.commit()
    db.refresh(req)
    return {"id": req.id, "status": req.status}


@router.put("/connections/{req_id}")
def respond_connection(req_id: int, payload: ConnectionRequestRespond, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    req = db.query(ConnectionRequest).filter(ConnectionRequest.id == req_id, ConnectionRequest.receiver_id == current_user.id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if payload.status not in ("accepted", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid status")
    req.status = payload.status
    db.add(
        Notification(
            user_id=req.sender_id,
            title=f"Request {payload.status.title()}",
            body=f"{current_user.first_name} {current_user.last_name} {payload.status} your connection request.",
            notif_type="request_update",
        )
    )
    db.commit()
    return {"id": req.id, "status": req.status}


# ---------- Blocked Users ----------
@router.get("/blocks")
def list_blocked(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(BlockedUser).filter(BlockedUser.user_id == current_user.id).all()
    ids = [r.blocked_user_id for r in rows]
    users = db.query(User).options(joinedload(User.profile)).filter(User.id.in_(ids)).all() if ids else []
    return {"items": [serialize_match_card(u, u.profile, current_user.id, db) for u in users]}


@router.post("/blocks")
def block_user(payload: BlockUserCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.query(BlockedUser).filter(BlockedUser.user_id == current_user.id, BlockedUser.blocked_user_id == payload.blockedUserId).first()
    if not existing:
        db.add(BlockedUser(user_id=current_user.id, blocked_user_id=payload.blockedUserId, reason=payload.reason))
        db.commit()
    return {"blocked": True}


@router.delete("/blocks/{blocked_user_id}")
def unblock_user(blocked_user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(BlockedUser).filter(BlockedUser.user_id == current_user.id, BlockedUser.blocked_user_id == blocked_user_id).first()
    if row:
        db.delete(row)
        db.commit()
    return {"unblocked": True}


# ---------- Notifications ----------
@router.get("/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.id.desc()).all()
    return {
        "items": [
            {
                "id": n.id,
                "title": n.title,
                "body": n.body,
                "type": n.notif_type,
                "isRead": n.is_read,
                "createdAt": n.created_at.isoformat() if n.created_at else None,
            }
            for n in rows
        ]
    }


@router.put("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"read": True}
