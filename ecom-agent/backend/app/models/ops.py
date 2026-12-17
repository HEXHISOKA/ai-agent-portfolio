"""TikTok Shop 店铺运营拟真数据集（字段参照 TikTok Shop Partner API 概念）。"""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base



class TkProduct(Base):
    __tablename__ = "tk_products"
    __table_args__ = {"comment": "TikTok Shop 商品目录（本店统一商品资料）"}

    product_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    sku: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    price_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, comment="参考零售价 USD")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ACTIVE", comment="ACTIVE 在售 / INACTIVE 停售")
    review_status: Mapped[str] = mapped_column(String(20), nullable=False, default="normal", comment="normal / pending_review")


class TkShop(Base):
    __tablename__ = "tk_shops"
    __table_args__ = {"comment": "TikTok Shop 店铺（多市场）"}

    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    market: Mapped[str] = mapped_column(String(16), nullable=False, comment="US/UK")
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    fx_rate_to_usd: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=1)
    timezone: Mapped[str] = mapped_column(String(40), nullable=False, default="UTC")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")


class TkProductCost(Base):
    __tablename__ = "tk_product_costs"
    __table_args__ = {"comment": "SKU 成本与定价参数（USD）"}

    product_id: Mapped[int] = mapped_column(ForeignKey("tk_products.id"), unique=True, nullable=False)
    sku: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    supplier: Mapped[str] = mapped_column(String(64), nullable=False)
    purchase_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    first_leg_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    packaging_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    fulfillment_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    platform_fee_rate: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False, default=0.08)
    payment_fee_rate: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False, default=0.02)
    affiliate_rate: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False, default=0.10)
    target_margin_rate: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False, default=0.18)
    min_margin_rate: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False, default=0.06)
    list_price_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    moq: Mapped[int] = mapped_column(Integer, nullable=False, default=50)


class TkOrder(Base):
    __tablename__ = "tk_orders"
    __table_args__ = {"comment": "TikTok Shop 订单（拟真）"}

    order_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    shop_id: Mapped[int] = mapped_column(ForeignKey("tk_shops.id"), nullable=False)
    market: Mapped[str] = mapped_column(String(16), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("tk_products.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    shipping_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    fx_rate_to_usd: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=1)
    # AWAITING_SHIPMENT / IN_TRANSIT / DELIVERED / COMPLETED / CANCELLED
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    order_date: Mapped[date] = mapped_column(Date, nullable=False)
    order_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    paid_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ship_by_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cancel_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tracking_no: Mapped[str | None] = mapped_column(String(64), nullable=True)
    carrier: Mapped[str | None] = mapped_column(String(32), nullable=True)
    warehouse: Mapped[str] = mapped_column(String(32), nullable=False, default="US-EAST")
    buyer_handle: Mapped[str | None] = mapped_column(String(64), nullable=True)
    buyer_region: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_affiliate: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    affiliate_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)


class TkAfterSale(Base):
    __tablename__ = "tk_after_sales"
    __table_args__ = {"comment": "TikTok Shop 售后/退换货申请（拟真）"}

    after_sale_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("tk_orders.id"), nullable=False)
    shop_id: Mapped[int] = mapped_column(ForeignKey("tk_shops.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("tk_products.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(32), nullable=False)
    return_type: Mapped[str] = mapped_column(String(24), nullable=False, comment="REFUND/RETURN_AND_REFUND/REPLACEMENT/EXCHANGE")
    reason_code: Mapped[str] = mapped_column(String(32), nullable=False)
    reason_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    fx_rate_to_usd: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=1)
    created_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class TkReview(Base):
    __tablename__ = "tk_reviews"
    __table_args__ = {"comment": "TikTok Shop 评价（多语言拟真）"}

    review_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    shop_id: Mapped[int] = mapped_column(ForeignKey("tk_shops.id"), nullable=False)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("tk_orders.id"), nullable=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("tk_products.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(32), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="en")
    market: Mapped[str] = mapped_column(String(16), nullable=False)
    created_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    img: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="评价晒图相对路径")
    has_image: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    helpful_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reply_status: Mapped[str] = mapped_column(String(16), nullable=False, default="none")


class TkInventory(Base):
    __tablename__ = "tk_inventory"
    __table_args__ = (
        UniqueConstraint("shop_id", "product_id", name="uq_tk_inventory_shop_product"),
        {"comment": "店铺 SKU 库存快照（拟真）"},
    )

    shop_id: Mapped[int] = mapped_column(ForeignKey("tk_shops.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("tk_products.id"), nullable=False)
    sku: Mapped[str] = mapped_column(String(32), nullable=False)
    warehouse: Mapped[str] = mapped_column(String(32), nullable=False)
    on_hand: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reserved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    in_transit: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    safety_stock: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    in_transit_eta: Mapped[date | None] = mapped_column(Date, nullable=True)
    moq: Mapped[int] = mapped_column(Integer, nullable=False, default=50)


class TkAdSpend(Base):
    __tablename__ = "tk_ad_spend"
    __table_args__ = {"comment": "广告花费日汇总（拟真）"}

    spend_date: Mapped[date] = mapped_column(Date, nullable=False)
    shop_id: Mapped[int] = mapped_column(ForeignKey("tk_shops.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("tk_products.id"), nullable=False)
    campaign_name: Mapped[str] = mapped_column(String(80), nullable=False)
    spend_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    attributed_gmv_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ad_orders: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class OpsAlert(Base):
    __tablename__ = "ops_alerts"
    __table_args__ = {"comment": "运营异常预警与闭环工单"}

    alert_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    alert_date: Mapped[date] = mapped_column(Date, nullable=False)
    shop_id: Mapped[int | None] = mapped_column(ForeignKey("tk_shops.id"), nullable=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("tk_products.id"), nullable=True)
    alert_type: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="warning")
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    metric_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    baseline_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(16), nullable=True)
    evidence_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    assignee: Mapped[str | None] = mapped_column(String(64), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class OpsAlertEvent(Base):
    __tablename__ = "ops_alert_events"
    __table_args__ = {"comment": "预警处理时间线"}

    alert_id: Mapped[int] = mapped_column(ForeignKey("ops_alerts.id"), nullable=False)
    action: Mapped[str] = mapped_column(String(24), nullable=False)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class OpsBriefing(Base):
    __tablename__ = "ops_briefings"
    __table_args__ = {"comment": "每日晨报快照"}

    briefing_date: Mapped[date] = mapped_column(Date, unique=True, nullable=False)
    content_json: Mapped[str] = mapped_column(Text, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class OpsPushLog(Base):
    __tablename__ = "ops_push_logs"
    __table_args__ = {"comment": "外部推送尝试记录（飞书等）"}

    channel: Mapped[str] = mapped_column(String(20), nullable=False)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    message: Mapped[str] = mapped_column(String(255), nullable=False)
    payload_json: Mapped[str | None] = mapped_column(Text, nullable=True)
