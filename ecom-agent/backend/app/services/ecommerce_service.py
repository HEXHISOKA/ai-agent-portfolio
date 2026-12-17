"""商品 / 订单 / 评价只读查询：全部读取 TikTok 店铺统一数据表。"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import PageResponse
from app.models.alert_notification import AlertNotification
from app.models.diagnosis_report import DiagnosisReport
from app.models.ops import TkInventory, TkOrder, TkProduct, TkReview
from app.schemas.ecommerce import (
    OrderDetail,
    OrderItem,
    ProductAlertItem,
    ProductDetail,
    ProductItem,
    ProductOrderSummary,
    ProductReportItem,
    ProductReviewSummary,
    RatingBucket,
    ReviewItem,
)


def _fmt_dt(value: datetime | None) -> str | None:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


def _available_stock(db: Session, product_ids: list[int]) -> dict[int, int]:
    """可售库存 = 各店铺（在库 - 已占用）之和。"""
    if not product_ids:
        return {}
    stock: dict[int, int] = {}
    rows = db.query(TkInventory).filter(TkInventory.product_id.in_(product_ids)).all()
    for inv in rows:
        available = max(int(inv.on_hand or 0) - int(inv.reserved or 0), 0)
        stock[inv.product_id] = stock.get(inv.product_id, 0) + available
    return stock


def _product_dict(p: TkProduct, stock: int) -> dict:
    return {
        "id": p.id,
        "product_no": p.product_no,
        "sku": p.sku,
        "name": p.name,
        "category": p.category,
        "description": p.description,
        "price_usd": float(p.price_usd),
        "stock": stock,
        "status": p.status,
        "review_status": p.review_status,
        "create_time": _fmt_dt(p.create_time),
    }


def _order_dict(o: TkOrder, product_name: str) -> dict:
    return {
        "id": o.id,
        "order_no": o.order_no,
        "product_id": o.product_id,
        "product_name": product_name or "",
        "market": o.market,
        "buyer_handle": o.buyer_handle or "",
        "quantity": int(o.quantity or 0),
        "amount_usd": round(float(o.total_amount or 0) * float(o.fx_rate_to_usd or 1), 2),
        "currency": o.currency,
        "status": o.status,
        "order_time": _fmt_dt(o.order_time),
    }


def _review_dict(r: TkReview, product_name: str) -> dict:
    return {
        "id": r.id,
        "review_no": r.review_no,
        "product_id": r.product_id,
        "product_name": product_name or "",
        "order_id": r.order_id,
        "rating": r.rating,
        "content": r.content,
        "img": r.img,
        "language": r.language,
        "market": r.market,
        "create_time": _fmt_dt(r.created_at),
    }


def list_products(
    db: Session, page: int, page_size: int, keywords: str | None = None
) -> PageResponse:
    """分页查询商品列表（tk_products）"""
    query = db.query(TkProduct)
    if keywords:
        like = f"%{keywords.strip()}%"
        query = query.filter(
            or_(TkProduct.name.ilike(like), TkProduct.category.ilike(like), TkProduct.sku.ilike(like))
        )
    total = query.count()
    rows = (
        query.order_by(TkProduct.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    stock = _available_stock(db, [p.id for p in rows])
    items = [ProductItem.model_validate(_product_dict(p, stock.get(p.id, 0))) for p in rows]
    return PageResponse(list=items, total=total)


def list_orders(
    db: Session, page: int, page_size: int, keywords: str | None = None
) -> PageResponse:
    """分页查询订单列表（tk_orders）"""
    query = db.query(TkOrder, TkProduct.name.label("product_name")).outerjoin(
        TkProduct, TkOrder.product_id == TkProduct.id
    )
    if keywords:
        like = f"%{keywords.strip()}%"
        query = query.filter(
            or_(
                TkOrder.order_no.ilike(like),
                TkOrder.buyer_handle.ilike(like),
                TkProduct.name.ilike(like),
            )
        )
    total = query.count()
    rows = (
        query.order_by(TkOrder.order_time.desc(), TkOrder.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = [OrderItem.model_validate(_order_dict(order, product_name)) for order, product_name in rows]
    return PageResponse(list=items, total=total)


def list_reviews(
    db: Session, page: int, page_size: int, keywords: str | None = None
) -> PageResponse:
    """分页查询评价列表（tk_reviews）"""
    query = db.query(TkReview, TkProduct.name.label("product_name")).outerjoin(
        TkProduct, TkReview.product_id == TkProduct.id
    )
    if keywords:
        like = f"%{keywords.strip()}%"
        query = query.filter(
            or_(TkReview.content.ilike(like), TkProduct.name.ilike(like), TkReview.review_no.ilike(like))
        )
    total = query.count()
    rows = (
        query.order_by(TkReview.created_at.desc(), TkReview.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = [ReviewItem.model_validate(_review_dict(review, product_name)) for review, product_name in rows]
    return PageResponse(list=items, total=total)


def get_order_detail(db: Session, order_id: int):
    row = (
        db.query(TkOrder, TkProduct.name)
        .outerjoin(TkProduct, TkOrder.product_id == TkProduct.id)
        .filter(TkOrder.id == order_id)
        .first()
    )
    if row is None:
        raise BusinessException("订单不存在", code=404)
    order, product_name = row
    review = (
        db.query(TkReview)
        .filter(TkReview.order_id == order_id)
        .order_by(TkReview.id.desc())
        .first()
    )
    return OrderDetail(
        order=OrderItem.model_validate(_order_dict(order, product_name)),
        review=ReviewItem.model_validate(_review_dict(review, product_name)) if review else None,
    )


def get_product_detail(db: Session, product_id: int, user_id: int):
    product = db.get(TkProduct, product_id)
    if product is None:
        raise BusinessException("商品不存在", code=404)
    stock = _available_stock(db, [product_id]).get(product_id, 0)

    counts = dict(
        db.query(TkReview.rating, func.count(TkReview.id))
        .filter(TkReview.product_id == product_id)
        .group_by(TkReview.rating)
        .all()
    )
    avg = db.query(func.avg(TkReview.rating)).filter(TkReview.product_id == product_id).scalar()
    reviews = (
        db.query(TkReview)
        .filter(TkReview.product_id == product_id)
        .order_by(TkReview.created_at.desc(), TkReview.id.desc())
        .limit(5)
        .all()
    )
    # 订单数包含全部状态；成交额按 USD 折算并排除取消订单。
    order_count, amount_usd, last_time = db.query(
        func.count(TkOrder.id),
        func.sum(case(
            (TkOrder.status != "CANCELLED", TkOrder.total_amount * TkOrder.fx_rate_to_usd),
            else_=0,
        )),
        func.max(TkOrder.order_time),
    ).filter(TkOrder.product_id == product_id).one()
    orders = (
        db.query(TkOrder)
        .filter(TkOrder.product_id == product_id)
        .order_by(TkOrder.order_time.desc(), TkOrder.id.desc())
        .limit(3)
        .all()
    )
    # 报告与预警先按当前用户过滤再取最近三条。
    reports = (
        db.query(DiagnosisReport)
        .filter(DiagnosisReport.product_id == product_id, DiagnosisReport.created_by == user_id)
        .order_by(DiagnosisReport.id.desc())
        .limit(3)
        .all()
    )
    alerts = (
        db.query(AlertNotification)
        .filter(AlertNotification.product_id == product_id, AlertNotification.created_by == user_id)
        .order_by(AlertNotification.id.desc())
        .limit(3)
        .all()
    )
    return ProductDetail(
        product=ProductItem.model_validate(_product_dict(product, stock)),
        review_summary=ProductReviewSummary(
            review_count=sum(counts.values()),
            avg_rating=round(float(avg or 0), 2),
            bad_count=sum(n for rating, n in counts.items() if rating <= 2),
            rating_distribution=[RatingBucket(rating=star, count=counts.get(star, 0)) for star in range(1, 6)],
        ),
        recent_reviews=[ReviewItem.model_validate(_review_dict(r, product.name)) for r in reviews],
        order_summary=ProductOrderSummary(
            order_count=int(order_count or 0),
            total_amount_usd=round(float(amount_usd or Decimal("0")), 2),
            last_order_time=_fmt_dt(last_time),
        ),
        recent_orders=[OrderItem.model_validate(_order_dict(o, product.name)) for o in orders],
        reports=[ProductReportItem.model_validate(r) for r in reports],
        alerts=[ProductAlertItem.model_validate(a) for a in alerts],
    )
