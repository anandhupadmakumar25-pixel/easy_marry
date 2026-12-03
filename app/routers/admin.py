from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_admin, get_current_user, get_optional_user
from app.models.db_models import AdminQuery, CoinPackage, CoinTransaction, ConnectionRequest, User, UserProfile
from app.schemas.schemas import (
    AdminQueryCreate,
    AdminQueryReply,
    AdminUserVerifyUpdate,
    CoinPackageCreate,
    serialize_user,
)

router = APIRouter(prefix="/api", tags=["Admin & Queries"])


# ---------- Client + Admin Queries ----------
@router.post("/queries")
def create_query(payload: AdminQueryCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = AdminQuery(
        user_id=current_user.id,
        subject=payload.subject,
        category=payload.category,
        message=payload.message,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return {"id": q.id, "status": q.status, "subject": q.subject}


@router.get("/queries/mine")
def my_queries(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(AdminQuery).filter(AdminQuery.user_id == current_user.id).order_by(AdminQuery.id.desc()).all()
    return {
        "items": [
            {
                "id": r.id,
                "subject": r.subject,
                "category": r.category,
                "message": r.message,
                "status": r.status,
                "adminReply": r.admin_reply,
                "createdAt": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


# ---------- Admin Dashboard & Management ----------
@router.get("/admin/stats")
def admin_stats(_: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    total_users = db.query(User).filter(User.role != "admin").count()
    active_users = db.query(User).filter(User.role != "admin", User.is_active == True).count()
    aadhar_verified = db.query(User).filter(User.role != "admin", User.aadhar_verified == True).count()
    premium_users = db.query(User).filter(User.role != "admin", User.is_subscription_active == True).count()
    open_queries = db.query(AdminQuery).filter(AdminQuery.status != "resolved").count()
    total_connections = db.query(ConnectionRequest).count()
    accepted_connections = db.query(ConnectionRequest).filter(ConnectionRequest.status == "accepted").count()

    return {
        "totalUsers": total_users,
        "activeUsers": active_users,
        "aadharVerifiedUsers": aadhar_verified,
        "pendingVerifications": max(0, total_users - aadhar_verified),
        "premiumUsers": premium_users,
        "openQueries": open_queries,
        "totalConnections": total_connections,
        "acceptedConnections": accepted_connections,
    }


@router.get("/admin/users")
def admin_list_users(_: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    users = db.query(User).options(joinedload(User.profile)).filter(User.role != "admin").order_by(User.id.desc()).all()
    items = []
    for u in users:
        p = u.profile
        items.append(
            {
                **serialize_user(u),
                "gender": p.gender if p else None,
                "city": p.city if p else None,
                "state": p.state if p else None,
                "religion": p.religion if p else None,
                "occupation": p.occupation if p else None,
                "imageCount": len(p.image_details or []) if p else 0,
                "createdAt": u.created_at.isoformat() if u.created_at else None,
            }
        )
    return {"items": items, "total": len(items)}


@router.get("/users/admin/query/users")
def flutter_query_users(current_user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    """Matches Flutter AdminQueryResultModel used by HomeController.fetchProfiles()."""
    query = db.query(User).options(joinedload(User.profile)).filter(User.is_active == True, User.role != "admin")
    if current_user:
        query = query.filter(User.id != current_user.id)
    users = query.order_by(User.id.desc()).all()

    content = []
    for u in users:
        p = u.profile
        content.append(
            {
                "userId": u.id,
                "firstName": u.first_name,
                "lastName": u.last_name,
                "mobile": u.mobile,
                "email": u.email,
                "createdAt": u.created_at.isoformat() if u.created_at else None,
                "religion": p.religion if p else None,
                "caste": p.caste if p else None,
                "adminControlDetails": p.admin_control_details if p else {"isProfilePubliclyVisible": True, "isInteractionEnabled": True},
                "personalDetails": p.personal_details if p else {},
                "addressDetails": p.address_details if p else [],
                "userControlDetails": p.user_control_details if p else {},
            }
        )
    return {
        "content": content,
        "totalPages": 1,
        "currentPage": 0,
        "totalItems": len(content),
    }


@router.put("/admin/users/{user_id}")
def admin_update_user(user_id: int, payload: AdminUserVerifyUpdate, _: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    data = payload.model_dump(exclude_unset=True)
    mapping = {
        "aadharVerified": "aadhar_verified",
        "agentVerified": "agent_verified",
        "isActive": "is_active",
        "isSubscriptionActive": "is_subscription_active",
        "coinBalance": "coin_balance",
        "role": "role",
    }
    for k, v in data.items():
        if k in mapping:
            setattr(user, mapping[k], v)
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.get("/admin/queries")
def admin_list_queries(_: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    rows = db.query(AdminQuery).order_by(AdminQuery.id.desc()).all()
    items = []
    for r in rows:
        u = db.query(User).filter(User.id == r.user_id).first()
        items.append(
            {
                "id": r.id,
                "userId": r.user_id,
                "userName": f"{u.first_name} {u.last_name}".strip() if u else "Unknown",
                "userMobile": u.mobile if u else "",
                "subject": r.subject,
                "category": r.category,
                "message": r.message,
                "status": r.status,
                "adminReply": r.admin_reply,
                "createdAt": r.created_at.isoformat() if r.created_at else None,
            }
        )
    return {"items": items}


@router.put("/admin/queries/{query_id}")
def admin_reply_query(query_id: int, payload: AdminQueryReply, _: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    q = db.query(AdminQuery).filter(AdminQuery.id == query_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Query not found")
    q.status = payload.status
    q.admin_reply = payload.adminReply
    db.commit()
    return {"id": q.id, "status": q.status, "adminReply": q.admin_reply}


@router.post("/admin/packages")
def admin_create_package(payload: CoinPackageCreate, _: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    pkg = CoinPackage(
        name=payload.name,
        coins=payload.coins,
        bonus_coins=payload.bonusCoins,
        price_inr=payload.priceInr,
        badge=payload.badge,
        description=payload.description,
        is_active=payload.isActive,
    )
    db.add(pkg)
    db.commit()
    db.refresh(pkg)
    return {"id": pkg.id, "name": pkg.name}


@router.delete("/admin/packages/{package_id}")
def admin_delete_package(package_id: int, _: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    pkg = db.query(CoinPackage).filter(CoinPackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found")
    db.delete(pkg)
    db.commit()
    return {"deleted": True}
