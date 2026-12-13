from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db
from app.models import Coupon, User
from app.schemas import CouponCreate, CouponOutput

router = APIRouter(prefix="/coupons", tags=["coupons"])


@router.post("", response_model=CouponOutput, status_code=201)
def create_coupon(
    payload: CouponCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    expires_at = payload.expires_at
    if expires_at is not None:
        expires_at = expires_at.astimezone(timezone.utc).replace(tzinfo=None)
    coupon = Coupon(
        code=payload.code,
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        expires_at=expires_at,
        max_redemptions=payload.max_redemptions,
    )
    db.add(coupon)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Coupon code already exists") from None
    db.refresh(coupon)
    return coupon
