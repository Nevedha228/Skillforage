from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import UserXPLog, DailyActivity


def award_xp_once(
    db: Session,
    user_id: int,
    action_type: str,
    reference_id: str,
    xp_amount: int,
) -> int:
    """Persist an XP grant if this user/action/reference has not already been paid."""
    existing = (
        db.query(UserXPLog)
        .filter(
            UserXPLog.user_id == user_id,
            UserXPLog.action_type == action_type,
            UserXPLog.reference_id == str(reference_id),
        )
        .first()
    )
    if existing:
        return 0

    now = datetime.utcnow()
    db.add(
        UserXPLog(
            user_id=user_id,
            action_type=action_type,
            reference_id=str(reference_id),
            xp_amount=xp_amount,
            created_at=now,
        )
    )

    today_str = now.strftime("%Y-%m-%d")
    daily = (
        db.query(DailyActivity)
        .filter(DailyActivity.user_id == user_id, DailyActivity.date_str == today_str)
        .first()
    )
    if not daily:
        db.add(
            DailyActivity(
                user_id=user_id,
                date_str=today_str,
                actions_count=1,
                xp_earned=xp_amount,
                last_active_at=now,
            )
        )
    else:
        daily.actions_count += 1
        daily.xp_earned += xp_amount
        daily.last_active_at = now
    return xp_amount


def total_user_xp(db: Session, user_id: int) -> int:
    return db.query(func.sum(UserXPLog.xp_amount)).filter(UserXPLog.user_id == user_id).scalar() or 0
