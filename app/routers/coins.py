from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.db_models import CoinPackage, CoinTransaction, ContactUnlock, Notification, User
from app.schemas.schemas import PurchaseCoinsRequest, UnlockContactRequest

router = APIRouter(prefix="/api/coins", tags=["Coins & Subscriptions"])

CONTACT_UNLOCK_COST = 10


@router.get("/packages")
def list_packages(db: Session = Depends(get_db)):
    pkgs = db.query(CoinPackage).filter(CoinPackage.is_active == True).order_by(CoinPackage.price_inr.asc()).all()
    return {
        "items": [
            {
                "id": p.id,
                "name": p.name,
                "coins": p.coins,
                "bonusCoins": p.bonus_coins,
                "priceInr": p.price_inr,
                "badge": p.badge,
                "description": p.description,
                "isActive": p.is_active,
            }
            for p in pkgs
        ]
    }


@router.get("/wallet")
def get_wallet(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    txs = (
        db.query(CoinTransaction)
        .filter(CoinTransaction.user_id == current_user.id)
        .order_by(CoinTransaction.id.desc())
        .limit(30)
        .all()
    )
    return {
        "balance": current_user.coin_balance,
        "isSubscriptionActive": bool(current_user.is_subscription_active),
        "transactions": [
            {
                "id": t.id,
                "amount": t.amount,
                "type": t.tx_type,
                "description": t.description,
                "createdAt": t.created_at.isoformat() if t.created_at else None,
            }
            for t in txs
        ],
    }


@router.post("/purchase")
def purchase_coins(payload: PurchaseCoinsRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pkg = db.query(CoinPackage).filter(CoinPackage.id == payload.packageId, CoinPackage.is_active == True).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found")

    total_coins = pkg.coins + pkg.bonus_coins
    current_user.coin_balance = (current_user.coin_balance or 0) + total_coins
    current_user.is_subscription_active = True

    db.add(
        CoinTransaction(
            user_id=current_user.id,
            amount=total_coins,
            tx_type="purchase",
            description=f"Purchased {pkg.name} ({pkg.coins} + {pkg.bonus_coins} bonus)",
        )
    )
    db.add(
        Notification(
            user_id=current_user.id,
            title="Coins Added!",
            body=f"{total_coins} coins credited from {pkg.name} package.",
            notif_type="coins",
        )
    )
    db.commit()
    return {
        "success": True,
        "addedCoins": total_coins,
        "balance": current_user.coin_balance,
        "packageName": pkg.name,
    }


@router.post("/unlock-contact")
def unlock_contact(payload: UnlockContactRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = (
        db.query(ContactUnlock)
        .filter(ContactUnlock.user_id == current_user.id, ContactUnlock.target_user_id == payload.targetUserId)
        .first()
    )
    if existing:
        return {"unlocked": True, "balance": current_user.coin_balance}

    if (current_user.coin_balance or 0) < CONTACT_UNLOCK_COST:
        raise HTTPException(status_code=402, detail="Insufficient coins. Please purchase a coin package.")

    current_user.coin_balance -= CONTACT_UNLOCK_COST
    db.add(ContactUnlock(user_id=current_user.id, target_user_id=payload.targetUserId))
    db.add(
        CoinTransaction(
            user_id=current_user.id,
            amount=-CONTACT_UNLOCK_COST,
            tx_type="unlock_contact",
            description=f"Unlocked contact for profile #{payload.targetUserId}",
            target_user_id=payload.targetUserId,
        )
    )
    db.commit()
    return {"unlocked": True, "balance": current_user.coin_balance}
