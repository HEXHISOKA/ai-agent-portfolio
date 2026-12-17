"""首页业务规模与口碑统计：统一读取 tk_products / tk_orders / tk_reviews（USD 口径）。"""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.alert_notification import AlertNotification
from app.models.diagnosis_report import DiagnosisReport
from app.models.ops import TkOrder, TkProduct, TkReview


def _money(value) -> str:
    return str((value or Decimal("0")).quantize(Decimal("0.01")))


def get_overview(db: Session, user_id: int, trend_days: int = 30):
    count = lambda model, *where: db.scalar(select(func.count()).select_from(model).where(*where)) or 0
    amount = db.scalar(
        select(func.sum(TkOrder.total_amount * TkOrder.fx_rate_to_usd))
        .where(TkOrder.status != "CANCELLED")
    ) or Decimal("0")
    cards = {
        "product_count": count(TkProduct),
        "order_count": count(TkOrder),
        "review_count": count(TkReview),
        "avg_rating": round(float(db.scalar(select(func.avg(TkReview.rating))) or 0), 2),
        "total_amount": _money(amount),
        "pending_review_products": count(TkProduct, TkProduct.review_status == "pending_review"),
        "high_risk_reports": count(
            DiagnosisReport, DiagnosisReport.created_by == user_id, DiagnosisReport.risk_level == "high"
        ),
        "unread_alerts": count(
            AlertNotification, AlertNotification.created_by == user_id, AlertNotification.is_read == 0
        ),
    }
    today = date.today()
    start = today - timedelta(days=trend_days - 1)
    # 金额按 USD 汇总：订单笔数含全部状态，成交额只计非取消订单。
    trend_rows = db.execute(
        select(
            TkOrder.order_date,
            func.count(TkOrder.id),
            func.sum(case(
                (TkOrder.status != "CANCELLED", TkOrder.total_amount * TkOrder.fx_rate_to_usd),
                else_=0,
            )),
        )
        .where(TkOrder.order_date >= start, TkOrder.order_date <= today)
        .group_by(TkOrder.order_date)
    ).all()
    by_day = {row[0]: (row[1], row[2]) for row in trend_rows}
    trend = []
    for offset in range(trend_days):
        current = start + timedelta(days=offset)
        n, value = by_day.get(current, (0, Decimal("0")))
        trend.append({"date": current.isoformat(), "count": int(n or 0), "amount": _money(value)})

    rating_counts = dict(db.execute(
        select(TkReview.rating, func.count()).group_by(TkReview.rating)
    ).all())
    ratings = [{"rating": star, "count": int(rating_counts.get(star, 0))} for star in range(1, 6)]

    bad = func.sum(case((TkReview.rating <= 2, 1), else_=0))
    worst = db.execute(
        select(TkProduct.id, TkProduct.name, func.count(TkReview.id), func.avg(TkReview.rating), bad)
        .join(TkReview, TkProduct.id == TkReview.product_id)
        .group_by(TkProduct.id, TkProduct.name)
        .order_by(bad.desc(), func.avg(TkReview.rating), TkProduct.id)
        .limit(5)
    ).all()
    # 预警通知仍按当前用户过滤，外连接保留没有关联商品的记录。
    alerts = db.execute(
        select(AlertNotification, TkProduct.name.label("product_name"))
        .outerjoin(TkProduct, AlertNotification.product_id == TkProduct.id)
        .where(AlertNotification.created_by == user_id)
        .order_by(AlertNotification.id.desc())
        .limit(5)
    ).all()
    return {
        "cards": cards,
        "trend_days": trend_days,
        "order_trend": trend,
        "rating_distribution": ratings,
        "worst_products": [
            {
                "product_id": pid,
                "product_name": name,
                "review_count": int(n or 0),
                "avg_rating": round(float(avg or 0), 2),
                "bad_count": int(low or 0),
            }
            for pid, name, n, avg, low in worst
        ],
        "recent_alerts": [
            {
                "id": row.id,
                "product_id": row.product_id,
                "content": row.content,
                "product_name": product_name,
                "create_time": row.create_time,
                "is_read": row.is_read,
                "level": row.level,
            }
            for row, product_name in alerts
        ],
    }
