from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_serializer


class ProductItem(BaseModel):
    """商品只读模型（TikTok 商品目录格式）"""

    id: int
    product_no: str
    sku: str
    name: str
    category: str
    description: str
    price_usd: float
    stock: int
    status: str
    review_status: str
    create_time: datetime | str | None = None

    @field_serializer("create_time")
    def _create_time(self, v):
        return v.strftime("%Y-%m-%d %H:%M:%S") if isinstance(v, datetime) else v


class OrderItem(BaseModel):
    """订单只读模型（TikTok Shop 订单格式，金额折算 USD）"""

    id: int
    order_no: str
    product_id: int
    product_name: str
    market: str
    buyer_handle: str
    quantity: int
    amount_usd: float
    currency: str
    status: str
    order_time: datetime | str | None = None

    @field_serializer("order_time")
    def _order_time(self, v):
        return v.strftime("%Y-%m-%d %H:%M:%S") if isinstance(v, datetime) else v


class ReviewItem(BaseModel):
    """评价只读模型（TikTok 评价格式）"""

    id: int
    review_no: str
    product_id: int
    product_name: str
    order_id: int | None = None
    rating: int
    content: str
    img: str | None = None
    language: str
    market: str
    create_time: datetime | str | None = None

    @field_serializer("create_time")
    def _create_time(self, v):
        return v.strftime("%Y-%m-%d %H:%M:%S") if isinstance(v, datetime) else v


class RatingBucket(BaseModel):
    rating: int
    count: int


class ProductReviewSummary(BaseModel):
    review_count: int
    avg_rating: float
    bad_count: int
    rating_distribution: list[RatingBucket]


class ProductOrderSummary(BaseModel):
    order_count: int
    total_amount_usd: float
    last_order_time: datetime | str | None = None

    @field_serializer("last_order_time")
    def _time(self, value):
        return value.strftime("%Y-%m-%d %H:%M:%S") if isinstance(value, datetime) else value


class ProductReportItem(BaseModel):
    id: int
    question: str
    summary: str
    route: str | None = None
    risk_level: str
    evidence_count: int
    product_id: int | None = None
    create_time: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

    @field_serializer("create_time")
    def _time(self, value: datetime | None) -> str | None:
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


class ProductAlertItem(BaseModel):
    id: int
    title: str
    content: str
    level: str
    product_id: int | None = None
    is_read: int
    create_time: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

    @field_serializer("create_time")
    def _time(self, value: datetime | None) -> str | None:
        return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


class ProductDetail(BaseModel):
    product: ProductItem
    review_summary: ProductReviewSummary
    recent_reviews: list[ReviewItem]
    order_summary: ProductOrderSummary
    recent_orders: list[OrderItem]
    reports: list[ProductReportItem]
    alerts: list[ProductAlertItem]


class OrderDetail(BaseModel):
    order: OrderItem
    review: ReviewItem | None = None
