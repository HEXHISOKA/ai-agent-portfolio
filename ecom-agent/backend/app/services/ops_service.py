"""TikTok 店铺运营分析服务：晨报、异常预警闭环、售后、利润定价、履约库存。

全部基于本店拟真数据集（tk_* 表），所有时间窗口以库内最新业务日为锚点。
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.ops import (
    OpsAlert, OpsAlertEvent, OpsBriefing, OpsPushLog, TkAdSpend, TkAfterSale,
    TkInventory, TkOrder, TkProduct, TkProductCost, TkReview, TkShop,
)

REASON_LABELS = {
    "QUALITY_ISSUE": "质量问题 / 功能缺陷",
    "SIZE_ISSUE": "尺码 / 版型不合",
    "NOT_AS_DESCRIBED": "与描述 / 图片不符",
    "DAMAGED_PACKAGING": "包装破损 / 运输损坏",
    "LOGISTICS_DELAY": "物流延迟",
    "NO_LONGER_NEEDED": "不想要了",
    "WRONG_ITEM": "错发 / 漏发",
    "OTHER": "其他",
}
RETURN_TYPE_LABELS = {
    "REFUND": "仅退款",
    "RETURN_AND_REFUND": "退货退款",
    "REPLACEMENT": "补发",
    "EXCHANGE": "换货",
}
AFTER_SALE_STATUS_LABELS = {
    "PENDING_REVIEW": "待商家审核",
    "BUYER_SHIPPED": "买家已寄回",
    "COMPLETED": "已完成",
    "REJECTED": "已拒绝",
    "CANCELLED": "已取消",
}
ALERT_TYPE_LABELS = {
    "negative_review_spike": "差评激增",
    "refund_spike": "售后退款异常",
    "late_fulfillment": "履约超时",
    "stockout_risk": "缺货风险",
    "overstock_risk": "库存积压",
    "margin_breach": "利润跌破底线",
    "sales_anomaly": "销售异动",
}
SEVERITY_LABELS = {"critical": "严重", "warning": "预警", "info": "提示"}
ALERT_STATUS_LABELS = {
    "open": "待处理", "acknowledged": "已认领", "in_progress": "处理中", "resolved": "已解决",
}
ALERT_EVENT_LABELS = {
    "created": "系统生成预警", "acknowledged": "认领预警", "assigned": "指派负责人",
    "started": "开始处理", "resolved": "标记已解决", "reopened": "重新打开",
}

# 市场/数据源接入状态：当前全部为未接入 / 仅使用拟真数据
INTEGRATIONS = [
    {"key": "feishu", "name": "飞书机器人推送", "category": "协同", "connected": False,
     "status_label": "飞书授权未接入", "detail": "未配置飞书应用凭证；推送请求只记录日志，不发送真实消息。"},
    {"key": "tiktok_shop", "name": "TikTok Shop 店铺 API", "category": "店铺数据", "connected": False,
     "status_label": "TikTok Shop 授权未接入", "detail": "订单/售后/评价/库存当前来自拟真数据集，不是实时平台数据。"},
    {"key": "tiktok_affiliate", "name": "TikTok Shop 内容与达人 API", "category": "内容与达人", "connected": False,
     "status_label": "内容与达人 API 尚未接入", "detail": "短视频漏斗、达人寄样/带货 ROI、直播场次需要 Affiliate/Content 数据权限。"},
    {"key": "tiktok_ads", "name": "TikTok 广告与直播数据 API", "category": "内容与达人", "connected": False,
     "status_label": "广告与直播 API 尚未接入", "detail": "广告投放与直播成交明细需单独申请 Marketing/Live 数据权限。"},
    {"key": "echotik", "name": "EchoTik 市场数据", "category": "市场对标", "connected": False,
     "status_label": "EchoTik API 尚未接入", "detail": "市场热销、竞品价格、类目大盘与达人榜需接入第三方数据。"},
    {"key": "kalodata", "name": "Kalodata 市场数据", "category": "市场对标", "connected": False,
     "status_label": "Kalodata API 尚未接入", "detail": "按量计费的市场数据源尚未配置密钥。"},
    {"key": "multilang", "name": "多语言语义与翻译服务", "category": "多语言", "connected": False,
     "status_label": "多语言服务待接入", "detail": "拟真数据含英文评价；更多语种向量模型、本地化文案词库待接入。"},
    {"key": "compliance", "name": "TikTok 合规词库 / 检测 API", "category": "合规风控", "connected": False,
     "status_label": "合规检测 API 尚未接入", "detail": "违禁词、功效宣称、侵权与认证规则库待接入，高风险判定需人工复核。"},
    {"key": "report_share", "name": "报表导出与分享服务", "category": "协同", "connected": False,
     "status_label": "报表分享服务尚未接入", "detail": "对外分享链接、定时导出与审批留痕待接入。"},
]


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _d(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _usd(amount: Any, rate: Any) -> float:
    return float(amount or 0) * float(rate or 1)


def _pct(new: float, old: float) -> float | None:
    if old == 0:
        return None if new == 0 else 100.0
    return round((new - old) / abs(old) * 100, 1)


def latest_biz_date(db: Session) -> date:
    val = db.query(func.max(TkOrder.order_date)).scalar()
    return _d(val) if val else date.today() - timedelta(days=1)


def get_shops(db: Session) -> list[dict[str, Any]]:
    return [
        {"id": s.id, "code": s.code, "name": s.name, "market": s.market,
         "currency": s.currency, "fx_rate_to_usd": float(s.fx_rate_to_usd)}
        for s in db.query(TkShop).order_by(TkShop.id).all()
    ]


def _products(db: Session) -> dict[int, TkProduct]:
    return {p.id: p for p in db.query(TkProduct).all()}


def _shops(db: Session) -> dict[int, TkShop]:
    return {s.id: s for s in db.query(TkShop).all()}


def _costs(db: Session) -> dict[int, TkProductCost]:
    return {c.product_id: c for c in db.query(TkProductCost).all()}


def get_integrations() -> list[dict[str, Any]]:
    return [dict(item) for item in INTEGRATIONS]


# ---------------------------------------------------------------------------
# 窗口统计基础
# ---------------------------------------------------------------------------

def _orders_between(db: Session, start: date, end: date, shop_id: int | None = None) -> list[TkOrder]:
    q = db.query(TkOrder).filter(TkOrder.order_date >= start, TkOrder.order_date <= end)
    if shop_id:
        q = q.filter(TkOrder.shop_id == shop_id)
    return q.all()


def _after_sales_between(db: Session, start: date, end: date, shop_id: int | None = None) -> list[TkAfterSale]:
    q = db.query(TkAfterSale).filter(TkAfterSale.created_date >= start, TkAfterSale.created_date <= end)
    if shop_id:
        q = q.filter(TkAfterSale.shop_id == shop_id)
    return q.all()


def _reviews_between(db: Session, start: date, end: date, shop_id: int | None = None) -> list[TkReview]:
    q = db.query(TkReview).filter(TkReview.created_date >= start, TkReview.created_date <= end)
    if shop_id:
        q = q.filter(TkReview.shop_id == shop_id)
    return q.all()


def _sales_totals(orders: list[TkOrder]) -> dict[str, Any]:
    valid = [o for o in orders if o.status != "CANCELLED"]
    gmv = sum(_usd(o.total_amount, o.fx_rate_to_usd) for o in valid)
    units = sum(int(o.quantity or 0) for o in valid)
    return {
        "gmv_usd": round(gmv, 2), "orders": len(valid), "units": units,
        "cancelled": len(orders) - len(valid),
        "aov_usd": round(gmv / len(valid), 2) if valid else 0.0,
    }


def _refund_totals(after_sales: list[TkAfterSale]) -> dict[str, Any]:
    amount = sum(_usd(a.refund_amount, a.fx_rate_to_usd) for a in after_sales)
    return {"requests": len(after_sales), "refund_usd": round(amount, 2)}


# ---------------------------------------------------------------------------
# 履约与库存核心
# ---------------------------------------------------------------------------

def _inventory_risk_rows(db: Session, shop_id: int | None = None) -> list[dict[str, Any]]:
    shops = _shops(db)
    products = _products(db)
    anchor = latest_biz_date(db)
    start = anchor - timedelta(days=6)
    orders = _orders_between(db, start, anchor, shop_id)
    sales7: dict[tuple[int, int], int] = defaultdict(int)
    for o in orders:
        if o.status != "CANCELLED":
            sales7[(o.shop_id, o.product_id)] += int(o.quantity or 0)

    q = db.query(TkInventory)
    if shop_id:
        q = q.filter(TkInventory.shop_id == shop_id)
    inventories = q.all()
    costs = _costs(db)
    rows: list[dict[str, Any]] = []
    for inv in inventories:
        shop = shops.get(inv.shop_id)
        product = products.get(inv.product_id)
        if not shop or not product:
            continue
        units7 = sales7.get((inv.shop_id, inv.product_id), 0)
        daily = units7 / 7.0
        available = max(int(inv.on_hand or 0) - int(inv.reserved or 0), 0)
        if daily > 0:
            cover = available / daily
        else:
            cover = 999.0
        lead = int(inv.lead_time_days or (costs.get(inv.product_id).lead_time_days if costs.get(inv.product_id) else 15))
        if available <= 0 or cover < min(lead * 0.5, 5) or cover < 3:
            risk, label = "critical", "缺货高风险"
        elif daily >= 0.3 and (cover < lead + 5 or available < int(inv.safety_stock or 0)):
            risk, label = "warning", "补货预警"
        elif cover < lead + 5:
            risk, label = "warning", "补货预警"
        elif cover > 65 and int(inv.on_hand or 0) >= 50:
            risk, label = "overstock", "库存积压"
        else:
            risk, label = "healthy", "库存健康"
        target_need = daily * (lead + 14)
        deficit = target_need - available - int(inv.in_transit or 0)
        moq = max(int(inv.moq or 1), 1)
        if risk in ("critical", "warning") and deficit > 0:
            reorder = int(math.ceil(deficit / moq) * moq)
            suggestion = f"建议补货 {reorder} 件（MOQ {moq}）"
        elif risk == "overstock":
            reorder = 0
            suggestion = "暂停补货，评估促销 / 调拨消化"
        elif risk == "healthy":
            reorder = 0
            suggestion = "按计划补货"
        else:
            reorder = 0
            suggestion = "可售覆盖充足，暂缓补货"
        rows.append({
            "shop_id": inv.shop_id, "shop_name": shop.name, "market": shop.market,
            "product_id": inv.product_id, "product_name": product.name, "sku": inv.sku,
            "warehouse": inv.warehouse,
            "on_hand": inv.on_hand, "reserved": inv.reserved, "available": available,
            "in_transit": inv.in_transit, "safety_stock": inv.safety_stock,
            "daily_sales_7d": round(daily, 2), "cover_days": round(min(cover, 999), 1),
            "lead_time_days": lead, "in_transit_eta": _iso(inv.in_transit_eta),
            "risk_level": risk, "risk_label": label, "suggestion": suggestion,
            "reorder_qty": reorder,
        })
    order = {"critical": 0, "warning": 1, "overstock": 2, "healthy": 3}
    rows.sort(key=lambda r: (order.get(r["risk_level"], 9), r["cover_days"], -r["on_hand"]))
    return rows


def fulfillment_overview(db: Session, days: int = 7, shop_id: int | None = None) -> dict[str, Any]:
    days = max(1, min(int(days or 7), 90))
    anchor = latest_biz_date(db)
    start = anchor - timedelta(days=days - 1)
    ref = datetime.combine(anchor, time(23, 59, 59))
    orders = _orders_between(db, start, anchor, shop_id)
    shops, products = _shops(db), _products(db)

    valid = [o for o in orders if o.status != "CANCELLED"]
    due = [o for o in valid if o.ship_by_time and o.ship_by_time <= ref]
    on_time = [o for o in due if o.shipped_at and o.shipped_at <= o.ship_by_time]
    overdue_unshipped = [o for o in due if o.shipped_at is None]
    late_shipped = [o for o in due if o.shipped_at and o.shipped_at > o.ship_by_time]
    late_total = len(overdue_unshipped) + len(late_shipped)
    shipped = [o for o in orders if o.shipped_at]
    ship_hours = [
        (o.shipped_at - (o.paid_time or o.order_time)).total_seconds() / 3600 for o in shipped
    ]
    delivered = [o for o in orders if o.delivered_at and o.shipped_at]
    delivery_days = [(o.delivered_at - o.shipped_at).total_seconds() / 86400 for o in delivered]

    # 每日及时发货趋势
    daily: dict[str, dict[str, Any]] = {}
    for o in valid:
        if not o.ship_by_time or o.ship_by_time > ref:
            continue
        key = o.order_date.isoformat()
        row = daily.setdefault(key, {"date": key, "due": 0, "on_time": 0, "late": 0})
        row["due"] += 1
        if o.shipped_at and o.shipped_at <= o.ship_by_time:
            row["on_time"] += 1
        else:
            row["late"] += 1
    trend = []
    for key in sorted(daily):
        row = daily[key]
        row["on_time_rate"] = round(row["on_time"] / row["due"] * 100, 1) if row["due"] else 0.0
        trend.append(row)

    exceptions: list[dict[str, Any]] = []
    for o in overdue_unshipped:
        shop = shops.get(o.shop_id)
        product = products.get(o.product_id)
        hours = (ref - o.ship_by_time).total_seconds() / 3600
        exceptions.append({
            "order_no": o.order_no, "shop_name": shop.name if shop else o.market,
            "product_name": product.name if product else str(o.product_id),
            "issue": "超 SLA 未发货", "status": o.status,
            "order_time": _iso(o.order_time), "ship_by_time": _iso(o.ship_by_time),
            "shipped_at": None, "late_hours": round(hours, 1),
            "warehouse": o.warehouse, "tracking_no": None,
        })
    for o in late_shipped:
        shop = shops.get(o.shop_id)
        product = products.get(o.product_id)
        hours = (o.shipped_at - o.ship_by_time).total_seconds() / 3600
        exceptions.append({
            "order_no": o.order_no, "shop_name": shop.name if shop else o.market,
            "product_name": product.name if product else str(o.product_id),
            "issue": "延迟发货", "status": o.status,
            "order_time": _iso(o.order_time), "ship_by_time": _iso(o.ship_by_time),
            "shipped_at": _iso(o.shipped_at), "late_hours": round(hours, 1),
            "warehouse": o.warehouse, "tracking_no": o.tracking_no,
        })
    exceptions.sort(key=lambda x: -x["late_hours"])

    inv_rows = _inventory_risk_rows(db, shop_id)
    risk_counts = {
        "critical": sum(1 for r in inv_rows if r["risk_level"] == "critical"),
        "warning": sum(1 for r in inv_rows if r["risk_level"] == "warning"),
        "overstock": sum(1 for r in inv_rows if r["risk_level"] == "overstock"),
        "healthy": sum(1 for r in inv_rows if r["risk_level"] == "healthy"),
    }
    return {
        "anchor_date": anchor.isoformat(), "days": days,
        "kpis": {
            "order_count": len(valid),
            "cancelled_count": len(orders) - len(valid),
            "cancel_rate_pct": round((len(orders) - len(valid)) / len(orders) * 100, 2) if orders else 0.0,
            "due_count": len(due),
            "on_time_count": len(on_time),
            "late_count": len(due) - len(on_time),
            "on_time_rate_pct": round(len(on_time) / len(due) * 100, 1) if due else 100.0,
            "overdue_unshipped": len(overdue_unshipped),
            "avg_ship_hours": round(sum(ship_hours) / len(ship_hours), 1) if ship_hours else 0.0,
            "avg_delivery_days": round(sum(delivery_days) / len(delivery_days), 1) if delivery_days else 0.0,
            **{f"inventory_{k}": v for k, v in risk_counts.items()},
        },
        "trend": trend,
        "exceptions": exceptions[:20],
        "inventory": inv_rows,
    }


# ---------------------------------------------------------------------------
# 利润与价格底线
# ---------------------------------------------------------------------------

def _profit_rows(db: Session, start: date, end: date, shop_id: int | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    products, costs = _products(db), _costs(db)
    orders = [o for o in _orders_between(db, start, end, shop_id) if o.status != "CANCELLED"]
    after_sales = _after_sales_between(db, start, end, shop_id)
    q = db.query(TkAdSpend).filter(TkAdSpend.spend_date >= start, TkAdSpend.spend_date <= end)
    if shop_id:
        q = q.filter(TkAdSpend.shop_id == shop_id)
    ad_rows = q.all()
    ad_by_product: dict[int, float] = defaultdict(float)
    for a in ad_rows:
        ad_by_product[a.product_id] += float(a.spend_usd or 0)

    agg: dict[int, dict[str, float]] = defaultdict(lambda: {
        "gmv": 0.0, "units": 0, "orders": 0, "refunds": 0.0, "affiliate": 0.0,
    })
    for o in orders:
        rate = float(o.fx_rate_to_usd or 1)
        row = agg[o.product_id]
        row["gmv"] += float(o.total_amount or 0) * rate
        row["units"] += int(o.quantity or 0)
        row["orders"] += 1
        row["affiliate"] += float(o.affiliate_fee or 0) * rate
    for a in after_sales:
        if a.product_id in agg:
            agg[a.product_id]["refunds"] += _usd(a.refund_amount, a.fx_rate_to_usd)

    totals = defaultdict(float)
    rows = []
    for pid, row in agg.items():
        product = products.get(pid)
        cost = costs.get(pid)
        if not product or not cost:
            continue
        gmv = row["gmv"]
        units = row["units"]
        if units <= 0:
            continue
        purchase = float(cost.purchase_cost); first_leg = float(cost.first_leg_cost)
        packaging = float(cost.packaging_cost); fulfillment_unit = float(cost.fulfillment_cost)
        landed = purchase + first_leg + packaging
        variable = landed + fulfillment_unit
        platform_rate = float(cost.platform_fee_rate); payment_rate = float(cost.payment_fee_rate)
        affiliate_rate = float(cost.affiliate_rate)
        target_rate = float(cost.target_margin_rate); min_rate = float(cost.min_margin_rate)

        cogs = units * landed
        fulfillment_cost = units * fulfillment_unit
        platform_fee = gmv * platform_rate
        payment_fee = gmv * payment_rate
        refunds = row["refunds"]
        affiliate = row["affiliate"]
        ad_spend = ad_by_product.get(pid, 0.0)
        net_profit = gmv - refunds - cogs - fulfillment_cost - platform_fee - payment_fee - affiliate - ad_spend
        net_margin = net_profit / gmv * 100 if gmv else 0.0
        avg_price = gmv / units
        denom_floor = 1 - platform_rate - payment_rate - affiliate_rate - min_rate
        denom_target = 1 - platform_rate - payment_rate - affiliate_rate - target_rate
        break_even = variable / max(1 - platform_rate - payment_rate, 0.01)
        floor = variable / max(denom_floor, 0.01)
        target_price = variable / max(denom_target, 0.01)
        if avg_price < floor or net_profit < 0:
            status, status_label = "critical", "跌破底线"
        elif avg_price < target_price or net_margin < min_rate * 100:
            status, status_label = "warning", "低于目标"
        else:
            status, status_label = "healthy", "健康"
        gap_floor = avg_price - floor
        max_discount = (1 - floor / avg_price) * 100 if avg_price > 0 else 0.0
        rows.append({
            "product_id": pid, "product_name": product.name, "sku": cost.sku,
            "supplier": cost.supplier,
            "gmv_usd": round(gmv, 2), "units": units, "orders": int(row["orders"]),
            "avg_price_usd": round(avg_price, 2),
            "landed_cost_usd": round(landed, 2),
            "fulfillment_unit_usd": round(fulfillment_unit, 2),
            "variable_cost_usd": round(variable, 2),
            "refund_usd": round(refunds, 2),
            "platform_fee_usd": round(platform_fee, 2),
            "payment_fee_usd": round(payment_fee, 2),
            "affiliate_fee_usd": round(affiliate, 2),
            "ad_spend_usd": round(ad_spend, 2),
            "cogs_usd": round(cogs, 2),
            "total_cost_usd": round(refunds + cogs + fulfillment_cost + platform_fee + payment_fee + affiliate + ad_spend, 2),
            "net_profit_usd": round(net_profit, 2),
            "net_margin_pct": round(net_margin, 2),
            "break_even_price_usd": round(break_even, 2),
            "floor_price_usd": round(floor, 2),
            "target_price_usd": round(target_price, 2),
            "gap_to_floor_usd": round(gap_floor, 2),
            "max_discount_pct": round(max_discount, 1),
            "status": status, "status_label": status_label,
            "target_margin_pct": round(target_rate * 100, 1),
            "min_margin_pct": round(min_rate * 100, 1),
        })
        for k in ("gmv_usd", "units", "refund_usd", "cogs_usd", "fulfillment_unit_usd",
                  "platform_fee_usd", "payment_fee_usd", "affiliate_fee_usd", "ad_spend_usd",
                  "net_profit_usd", "orders"):
            totals[k] += rows[-1][k]
        # totals 中 fulfillment_unit_usd 先累计单件履约成本，下面乘件数换算
    # 重算履约总成本（上面循环里按单件累加了，需按单位置换算）
    totals["fulfillment_cost_usd"] = sum(r["units"] * r["fulfillment_unit_usd"] for r in rows)
    totals.pop("fulfillment_unit_usd", None)
    order_map = {"critical": 0, "warning": 1, "healthy": 2}
    rows.sort(key=lambda r: (order_map.get(r["status"], 9), r["net_profit_usd"]))
    summary = {
        "gmv_usd": round(totals["gmv_usd"], 2),
        "units": int(totals["units"]),
        "orders": int(totals["orders"]),
        "refund_usd": round(totals["refund_usd"], 2),
        "cogs_usd": round(totals["cogs_usd"], 2),
        "fulfillment_cost_usd": round(totals["fulfillment_cost_usd"], 2),
        "platform_fee_usd": round(totals["platform_fee_usd"], 2),
        "payment_fee_usd": round(totals["payment_fee_usd"], 2),
        "affiliate_fee_usd": round(totals["affiliate_fee_usd"], 2),
        "ad_spend_usd": round(totals["ad_spend_usd"], 2),
        "net_profit_usd": round(totals["net_profit_usd"], 2),
        "net_margin_pct": round(totals["net_profit_usd"] / totals["gmv_usd"] * 100, 2) if totals["gmv_usd"] else 0.0,
        "below_floor_count": sum(1 for r in rows if r["status"] == "critical"),
        "below_target_count": sum(1 for r in rows if r["status"] == "warning"),
    }
    return rows, summary


def profit_analysis(db: Session, days: int = 30, shop_id: int | None = None) -> dict[str, Any]:
    days = max(1, min(int(days or 30), 90))
    anchor = latest_biz_date(db)
    start = anchor - timedelta(days=days - 1)
    rows, summary = _profit_rows(db, start, anchor, shop_id)
    return {
        "anchor_date": anchor.isoformat(), "days": days,
        "summary": summary, "products": rows,
        "cost_breakdown": [
            {"key": "cogs", "label": "采购+头程+包装", "value": summary["cogs_usd"]},
            {"key": "fulfillment", "label": "履约配送", "value": summary["fulfillment_cost_usd"]},
            {"key": "platform", "label": "平台佣金", "value": summary["platform_fee_usd"]},
            {"key": "payment", "label": "支付手续费", "value": summary["payment_fee_usd"]},
            {"key": "affiliate", "label": "达人佣金", "value": summary["affiliate_fee_usd"]},
            {"key": "ads", "label": "广告花费（拟真账单）", "value": summary["ad_spend_usd"]},
            {"key": "refund", "label": "退款损失", "value": summary["refund_usd"]},
        ],
        "assumptions": [
            "收入按订单实付金额折 USD；退款按售后申请金额计入损失（含处理中）。",
            "成本使用当前 SKU 成本表（采购、头程、包装、履约、平台/支付/达人佣金率）；历史批次差异未拆分。",
            "广告花费来自拟真广告日账单（TikTok Ads API 尚未接入），用于演示真实利润口径。",
            "未计税费、汇兑损益、仓储长期费用；价格底线 = 变动成本 ÷ (1 - 平台费率 - 支付费率 - 达人佣金率 - 最低利润率)。",
        ],
        "notice": "拟真数据集，非 TikTok 实时平台数据。",
    }


def price_check(db: Session, product_id: int, price_usd: float) -> dict[str, Any]:
    product = db.get(TkProduct, product_id)
    cost = db.query(TkProductCost).filter(TkProductCost.product_id == product_id).first()
    if not product or not cost:
        raise BusinessException("商品或成本资料不存在", code=404)
    if price_usd <= 0 or price_usd > 100000:
        raise BusinessException("请输入有效的美元售价")
    purchase = float(cost.purchase_cost); first_leg = float(cost.first_leg_cost)
    packaging = float(cost.packaging_cost); fulfillment = float(cost.fulfillment_cost)
    landed = purchase + first_leg + packaging
    variable = landed + fulfillment
    platform_rate = float(cost.platform_fee_rate); payment_rate = float(cost.payment_fee_rate)
    affiliate_rate = float(cost.affiliate_rate)
    target_rate = float(cost.target_margin_rate); min_rate = float(cost.min_margin_rate)
    platform_fee = price_usd * platform_rate
    payment_fee = price_usd * payment_rate
    affiliate_fee = price_usd * affiliate_rate
    profit = price_usd - variable - platform_fee - payment_fee - affiliate_fee
    margin = profit / price_usd * 100
    floor = variable / max(1 - platform_rate - payment_rate - affiliate_rate - min_rate, 0.01)
    target = variable / max(1 - platform_rate - payment_rate - affiliate_rate - target_rate, 0.01)
    break_even = variable / max(1 - platform_rate - payment_rate, 0.01)
    if price_usd < floor:
        verdict, verdict_label = "below_floor", "低于价格底线"
    elif price_usd < target:
        verdict, verdict_label = "below_target", "低于目标利润"
    else:
        verdict, verdict_label = "healthy", "达到目标利润"
    return {
        "product_id": product.id, "product_name": product.name, "price_usd": round(price_usd, 2),
        "breakdown": {
            "variable_cost_usd": round(variable, 2), "landed_cost_usd": round(landed, 2),
            "fulfillment_cost_usd": round(fulfillment, 2),
            "platform_fee_usd": round(platform_fee, 2), "payment_fee_usd": round(payment_fee, 2),
            "affiliate_fee_usd": round(affiliate_fee, 2),
        },
        "unit_profit_usd": round(profit, 2), "margin_pct": round(margin, 2),
        "break_even_price_usd": round(break_even, 2), "floor_price_usd": round(floor, 2),
        "target_price_usd": round(target, 2), "list_price_usd": float(cost.list_price_usd),
        "verdict": verdict, "verdict_label": verdict_label,
        "note": "测算已扣变动成本、平台/支付费率与默认达人佣金；未含广告费、退货损耗与税费。",
    }


# ---------------------------------------------------------------------------
# 售后分析
# ---------------------------------------------------------------------------

def after_sales_analysis(db: Session, days: int = 7, shop_id: int | None = None) -> dict[str, Any]:
    days = max(1, min(int(days or 7), 90))
    anchor = latest_biz_date(db)
    start = anchor - timedelta(days=days - 1)
    after_sales = _after_sales_between(db, start, anchor, shop_id)
    orders = _orders_between(db, start, anchor, shop_id)
    sales = _sales_totals(orders)
    refund = _refund_totals(after_sales)
    products, shops = _products(db), _shops(db)

    by_reason: dict[str, dict[str, Any]] = {}
    for a in after_sales:
        key = a.reason_code
        row = by_reason.setdefault(key, {"reason_code": key, "label": REASON_LABELS.get(key, key),
                                         "count": 0, "refund_usd": 0.0})
        row["count"] += 1
        row["refund_usd"] += _usd(a.refund_amount, a.fx_rate_to_usd)
    reason_rows = sorted(by_reason.values(), key=lambda r: (-r["count"], -r["refund_usd"]))
    total = len(after_sales)
    for r in reason_rows:
        r["share_pct"] = round(r["count"] / total * 100, 1) if total else 0.0
        r["refund_usd"] = round(r["refund_usd"], 2)

    by_product: dict[int, dict[str, Any]] = {}
    for a in after_sales:
        p = products.get(a.product_id)
        row = by_product.setdefault(a.product_id, {
            "product_id": a.product_id, "product_name": p.name if p else str(a.product_id),
            "count": 0, "refund_usd": 0.0,
        })
        row["count"] += 1
        row["refund_usd"] += _usd(a.refund_amount, a.fx_rate_to_usd)
    product_rows = sorted(by_product.values(), key=lambda r: (-r["refund_usd"], -r["count"]))
    for r in product_rows:
        r["refund_usd"] = round(r["refund_usd"], 2)

    daily: dict[str, dict[str, Any]] = {}
    for i in range(days):
        key = (start + timedelta(days=i)).isoformat()
        daily[key] = {"date": key, "count": 0, "refund_usd": 0.0}
    for a in after_sales:
        key = a.created_date.isoformat()
        row = daily.setdefault(key, {"date": key, "count": 0, "refund_usd": 0.0})
        row["count"] += 1
        row["refund_usd"] += _usd(a.refund_amount, a.fx_rate_to_usd)
    trend = []
    for key in sorted(daily):
        row = daily[key]
        row["refund_usd"] = round(row["refund_usd"], 2)
        trend.append(row)

    recent = []
    for a in sorted(after_sales, key=lambda x: (x.created_at, x.id), reverse=True)[:30]:
        shop = shops.get(a.shop_id); p = products.get(a.product_id)
        recent.append({
            "id": a.id, "after_sale_no": a.after_sale_no,
            "created_at": _iso(a.created_at), "shop_name": shop.name if shop else "",
            "market": shop.market if shop else "",
            "product_id": a.product_id, "product_name": p.name if p else str(a.product_id),
            "return_type": a.return_type, "return_type_label": RETURN_TYPE_LABELS.get(a.return_type, a.return_type),
            "reason_code": a.reason_code, "reason_label": REASON_LABELS.get(a.reason_code, a.reason_code),
            "reason_text": a.reason_text,
            "status": a.status, "status_label": AFTER_SALE_STATUS_LABELS.get(a.status, a.status),
            "refund_amount_usd": round(_usd(a.refund_amount, a.fx_rate_to_usd), 2),
            "currency": a.currency, "quantity": a.quantity,
        })
    pending = sum(1 for a in after_sales if a.status not in ("COMPLETED", "REJECTED", "CANCELLED"))
    return {
        "anchor_date": anchor.isoformat(), "days": days,
        "kpis": {
            "request_count": total,
            "pending_count": pending,
            "refund_amount_usd": refund["refund_usd"],
            "refund_rate_pct": round(refund["refund_usd"] / sales["gmv_usd"] * 100, 2) if sales["gmv_usd"] else 0.0,
            "gmv_usd": sales["gmv_usd"], "order_count": sales["orders"],
            "requests_per_100_orders": round(total / sales["orders"] * 100, 1) if sales["orders"] else 0.0,
        },
        "by_reason": reason_rows,
        "by_product": product_rows[:10],
        "trend": trend,
        "recent": recent,
    }


# ---------------------------------------------------------------------------
# 异常预警生成与闭环
# ---------------------------------------------------------------------------

def _serialize_alert(alert: OpsAlert, shops: dict[int, TkShop], products: dict[int, TkProduct],
                     events: list[OpsAlertEvent] | None = None) -> dict[str, Any]:
    shop = shops.get(alert.shop_id) if alert.shop_id else None
    product = products.get(alert.product_id) if alert.product_id else None
    evidence = None
    if alert.evidence_json:
        try:
            evidence = json.loads(alert.evidence_json)
        except Exception:
            evidence = None
    data = {
        "id": alert.id, "alert_no": alert.alert_no, "alert_date": _iso(alert.alert_date),
        "shop_id": alert.shop_id, "shop_name": shop.name if shop else "全店",
        "market": shop.market if shop else None,
        "product_id": alert.product_id, "product_name": product.name if product else None,
        "alert_type": alert.alert_type,
        "alert_type_label": ALERT_TYPE_LABELS.get(alert.alert_type, alert.alert_type),
        "severity": alert.severity, "severity_label": SEVERITY_LABELS.get(alert.severity, alert.severity),
        "title": alert.title, "summary": alert.summary,
        "metric_value": float(alert.metric_value) if alert.metric_value is not None else None,
        "baseline_value": float(alert.baseline_value) if alert.baseline_value is not None else None,
        "unit": alert.unit, "evidence": evidence,
        "status": alert.status, "status_label": ALERT_STATUS_LABELS.get(alert.status, alert.status),
        "assignee": alert.assignee,
        "due_date": _iso(alert.due_date),
        "resolved_at": _iso(alert.resolved_at),
        "resolution_note": alert.resolution_note,
        "created_at": _iso(alert.create_time),
        "event_count": len(events) if events is not None else None,
    }
    if events is not None:
        data["events"] = [{
            "id": e.id, "action": e.action,
            "action_label": ALERT_EVENT_LABELS.get(e.action, e.action),
            "actor": e.actor, "note": e.note, "created_at": _iso(e.create_time),
        } for e in events]
    return data


def _create_alert(db: Session, *, report_date: date, alert_type: str, severity: str,
                  title: str, summary: str, shop_id: int | None = None,
                  product_id: int | None = None, metric_value: float | None = None,
                  baseline_value: float | None = None, unit: str | None = None,
                  evidence: dict[str, Any] | None = None) -> OpsAlert | None:
    alert_no = f"ALT-{report_date:%Y%m%d}-{alert_type}-{shop_id or 0}-{product_id or 0}"
    existing = db.query(OpsAlert).filter(OpsAlert.alert_no == alert_no).first()
    if existing:
        return None
    alert = OpsAlert(
        alert_no=alert_no, alert_date=report_date, shop_id=shop_id, product_id=product_id,
        alert_type=alert_type, severity=severity, title=title, summary=summary,
        metric_value=metric_value, baseline_value=baseline_value, unit=unit,
        evidence_json=json.dumps(evidence or {}, ensure_ascii=False),
        status="open", due_date=report_date + timedelta(days=2),
    )
    db.add(alert)
    db.flush()
    db.add(OpsAlertEvent(alert_id=alert.id, action="created", actor="系统规则",
                         note="晨报规则自动识别异常并生成待处理工单"))
    return alert


def generate_alerts(db: Session, report_date: date | None = None) -> int:
    """按规则生成某业务日的异常预警（幂等：同规则同日同对象只生成一次）。"""
    anchor = report_date or latest_biz_date(db)
    win7 = (anchor - timedelta(days=6), anchor)
    prev7 = (anchor - timedelta(days=13), anchor - timedelta(days=7))
    ref = datetime.combine(anchor, time(23, 59, 59))
    shops, products = _shops(db), _products(db)
    us = next((s for s in shops.values() if s.market == "US"), None)
    created = 0

    # 1) 售后/退款异常（按商品近 7 日 vs 前 7 日）
    cur_as = _after_sales_between(db, *win7)
    prev_as = _after_sales_between(db, *prev7)
    cur_orders = _orders_between(db, *win7)
    prev_orders = _orders_between(db, *prev7)
    cur_sales = _sales_totals(cur_orders)
    prev_sales = _sales_totals(prev_orders)
    cur_ref = _refund_totals(cur_as)
    prev_ref = _refund_totals(prev_as)
    cur_rate = cur_ref["refund_usd"] / cur_sales["gmv_usd"] * 100 if cur_sales["gmv_usd"] else 0
    prev_rate = prev_ref["refund_usd"] / prev_sales["gmv_usd"] * 100 if prev_sales["gmv_usd"] else 0
    if cur_rate > max(prev_rate * 1.35, 6.0) and cur_ref["requests"] >= 5:
        alert = _create_alert(
            db, report_date=anchor, alert_type="refund_spike",
            severity="critical" if cur_rate >= prev_rate * 1.7 or cur_rate > 8 else "warning",
            title=f"售后退款率异常升高至 {cur_rate:.2f}%",
            summary=(f"近 7 日售后 {cur_ref['requests']} 单、退款 ${cur_ref['refund_usd']:,.0f}，"
                     f"退款率 {cur_rate:.2f}%（前 7 日 {prev_ref['requests']} 单 / {prev_rate:.2f}%）；"
                     f"其中质量类售后 {sum(1 for a in cur_as if a.reason_code == 'QUALITY_ISSUE')} 单，"
                     f"需重点核查鞋类商品。"),
            metric_value=round(cur_rate, 2), baseline_value=round(prev_rate, 2), unit="%",
            evidence={"window": [str(win7[0]), str(win7[1])], "requests": cur_ref["requests"],
                      "refund_usd": cur_ref["refund_usd"],
                      "quality_requests": sum(1 for a in cur_as if a.reason_code == "QUALITY_ISSUE")},
        )
        created += int(alert is not None)

    # 2) 差评激增（单商品负评 >= 5 且 >= 前 7 日 2 倍）
    cur_reviews = _reviews_between(db, *win7)
    prev_reviews = _reviews_between(db, *prev7)
    by_product_cur: dict[int, list[TkReview]] = defaultdict(list)
    by_product_prev: dict[int, list[TkReview]] = defaultdict(list)
    for r in cur_reviews:
        if r.rating <= 2:
            by_product_cur[r.product_id].append(r)
    for r in prev_reviews:
        if r.rating <= 2:
            by_product_prev[r.product_id].append(r)
    for pid, rows in sorted(by_product_cur.items(), key=lambda kv: -len(kv[1])):
        cur_n = len(rows)
        prev_n = len(by_product_prev.get(pid, []))
        if cur_n >= 5 and cur_n >= max(2 * prev_n, prev_n + 4):
            p = products.get(pid)
            texts = " ".join((r.content or "").lower() for r in rows)
            sole_hits = sum(1 for r in rows if any(w in (r.content or "").lower()
                                                  for w in ("sole", "glue", "separat", "unglue", "crack", "peel", "detach")))
            alert = _create_alert(
                db, report_date=anchor, alert_type="negative_review_spike",
                severity="critical" if cur_n >= 10 else "warning",
                title=f"差评激增：{p.name if p else pid} 近 7 日负评 {cur_n} 条",
                summary=(f"近 7 日 1–2 星差评 {cur_n} 条（前 7 日 {prev_n} 条），"
                         f"{sole_hits} 条提及鞋底开胶/脱胶/开裂/分离类问题；"
                         f"建议立即启动差评主题核查并排查对应批次。"),
                product_id=pid, metric_value=cur_n, baseline_value=prev_n, unit="条",
                evidence={"negative_review_ids": [r.review_no for r in rows[:20]],
                          "sole_related_count": sole_hits, "market": sorted({r.market for r in rows})},
            )
            created += int(alert is not None)
            break

    # 3) 履约超时（店铺级）
    for shop in shops.values():
        shop_orders = [o for o in cur_orders if o.shop_id == shop.id]
        valid = [o for o in shop_orders if o.status != "CANCELLED"]
        due = [o for o in valid if o.ship_by_time and o.ship_by_time <= ref]
        if not due:
            continue
        on_time = [o for o in due if o.shipped_at and o.shipped_at <= o.ship_by_time]
        overdue = [o for o in due if o.shipped_at is None]
        late_rate = (len(due) - len(on_time)) / len(due)
        if len(overdue) >= 5 or late_rate >= 0.15:
            alert = _create_alert(
                db, report_date=anchor, alert_type="late_fulfillment",
                severity="critical" if len(overdue) >= 10 or late_rate >= 0.25 else "warning",
                title=f"履约超时：{shop.name} {len(overdue)} 单超 SLA 未发货",
                summary=(f"近 7 日 {shop.name} 到期订单 {len(due)} 单，及时发货率 {len(on_time) / len(due) * 100:.1f}%；"
                         f"当前仍有 {len(overdue)} 单超过 24h SLA 未发货（仓库 {overdue[0].warehouse if overdue else '未知'}），"
                         f"另有 {len(due) - len(on_time) - len(overdue)} 单延迟发货。"),
                shop_id=shop.id, metric_value=len(overdue), baseline_value=round(late_rate * 100, 1), unit="单",
                evidence={"overdue_order_nos": [o.order_no for o in overdue[:15]],
                          "due_count": len(due), "on_time_rate_pct": round(len(on_time) / len(due) * 100, 1)},
            )
            created += int(alert is not None)

    # 4) 库存：缺货风险 / 积压
    inv_rows = _inventory_risk_rows(db)
    critical_inv = [r for r in inv_rows if r["risk_level"] == "critical"]
    warning_inv = [r for r in inv_rows if r["risk_level"] == "warning"]
    for r in critical_inv[:3]:
        alert = _create_alert(
            db, report_date=anchor, alert_type="stockout_risk",
            severity="critical" if r["cover_days"] < r["lead_time_days"] * 0.5 else "warning",
            title=f"库存告急：{r['product_name']}（{r['market']}）可售仅 {r['cover_days']} 天",
            summary=(f"{r['shop_name']} · {r['product_name']} 可用库存 {r['available']} 件，"
                     f"近 7 日日均销量 {r['daily_sales_7d']} 件，可售 {r['cover_days']} 天，"
                     f"采购交期 {r['lead_time_days']} 天；{r['suggestion']}。"),
            shop_id=r["shop_id"], product_id=r["product_id"],
            metric_value=r["cover_days"], baseline_value=r["lead_time_days"], unit="天",
            evidence={"available": r["available"], "in_transit": r["in_transit"],
                      "safety_stock": r["safety_stock"], "reorder_qty": r["reorder_qty"]},
        )
        created += int(alert is not None)
    for r in warning_inv[:2]:
        alert = _create_alert(
            db, report_date=anchor, alert_type="stockout_risk", severity="warning",
            title=f"补货预警：{r['product_name']}（{r['market']}）可售 {r['cover_days']} 天",
            summary=(f"{r['shop_name']} · {r['product_name']} 可用 {r['available']} 件，可售 {r['cover_days']} 天，"
                     f"低于采购交期 {r['lead_time_days']} 天 + 缓冲；{r['suggestion']}。"),
            shop_id=r["shop_id"], product_id=r["product_id"],
            metric_value=r["cover_days"], baseline_value=r["lead_time_days"], unit="天",
            evidence={"available": r["available"], "in_transit": r["in_transit"]},
        )
        created += int(alert is not None)
    overstock = [r for r in inv_rows if r["risk_level"] == "overstock"]
    for r in overstock[:1]:
        alert = _create_alert(
            db, report_date=anchor, alert_type="overstock_risk", severity="warning",
            title=f"库存积压：{r['product_name']}（{r['market']}）可售 {r['cover_days']} 天",
            summary=(f"{r['shop_name']} · {r['product_name']} 在库 {r['on_hand']} 件，"
                     f"日均销量 {r['daily_sales_7d']} 件，预计可售 {r['cover_days']} 天；{r['suggestion']}。"),
            shop_id=r["shop_id"], product_id=r["product_id"],
            metric_value=r["cover_days"], baseline_value=60, unit="天",
            evidence={"on_hand": r["on_hand"], "daily_sales_7d": r["daily_sales_7d"]},
        )
        created += int(alert is not None)

    # 5) 利润跌破底线（近 7 日）
    profit_rows, _ = _profit_rows(db, *win7)
    breach = [r for r in profit_rows if r["status"] == "critical"]
    for r in sorted(breach, key=lambda x: x["net_profit_usd"])[:2]:
        alert = _create_alert(
            db, report_date=anchor, alert_type="margin_breach",
            severity="critical" if r["net_profit_usd"] < 0 else "warning",
            title=f"利润预警：{r['product_name']} 近 7 日净利率 {r['net_margin_pct']}%",
            summary=(f"{r['product_name']} 近 7 日 GMV ${r['gmv_usd']:,.0f}，净利 ${r['net_profit_usd']:,.0f}"
                     f"（{r['net_margin_pct']}%），均价 ${r['avg_price_usd']} 低于价格底线 ${r['floor_price_usd']}；"
                     f"建议暂停折扣/广告放量并复核成本。"),
            product_id=r["product_id"], metric_value=r["net_margin_pct"],
            baseline_value=r["min_margin_pct"], unit="%",
            evidence={"avg_price_usd": r["avg_price_usd"], "floor_price_usd": r["floor_price_usd"],
                      "net_profit_usd": r["net_profit_usd"], "ad_spend_usd": r["ad_spend_usd"]},
        )
        created += int(alert is not None)

    # 6) 销售异动（分店铺昨日 vs 前 7 日均值）
    day_orders = _orders_between(db, anchor, anchor)
    prior_orders = _orders_between(db, anchor - timedelta(days=7), anchor - timedelta(days=1))
    for shop in shops.values():
        day_sales = _sales_totals([o for o in day_orders if o.shop_id == shop.id])
        prior_sales = _sales_totals([o for o in prior_orders if o.shop_id == shop.id])
        prior_avg = prior_sales["gmv_usd"] / 7 if prior_sales["gmv_usd"] else 0
        if prior_avg <= 0:
            continue
        delta = (day_sales["gmv_usd"] - prior_avg) / prior_avg * 100
        if delta <= -25 or delta >= 45:
            direction = "下滑" if delta < 0 else "激增"
            alert = _create_alert(
                db, report_date=anchor, alert_type="sales_anomaly",
                severity="critical" if abs(delta) >= 40 else "warning",
                title=f"销售异动：{shop.name} 昨日 GMV 较前 7 日均值{direction} {abs(delta):.0f}%",
                summary=(f"{anchor:%m-%d} {shop.name} GMV ${day_sales['gmv_usd']:,.0f}（{day_sales['orders']} 单），"
                         f"前 7 日日均 ${prior_avg:,.0f}，变动 {delta:+.1f}%；建议检查流量/活动/库存与 Listing 状态。"),
                shop_id=shop.id, metric_value=round(delta, 1), baseline_value=round(prior_avg, 2), unit="%",
                evidence={"day_gmv_usd": day_sales["gmv_usd"], "day_orders": day_sales["orders"],
                          "prior7_daily_avg_usd": round(prior_avg, 2)},
            )
            created += int(alert is not None)

    db.commit()
    return created


def list_alerts(db: Session, status: str | None = None, severity: str | None = None,
                shop_id: int | None = None, alert_type: str | None = None) -> list[dict[str, Any]]:
    q = db.query(OpsAlert)
    if status:
        q = q.filter(OpsAlert.status == status)
    if severity:
        q = q.filter(OpsAlert.severity == severity)
    if shop_id:
        q = q.filter(OpsAlert.shop_id == shop_id)
    if alert_type:
        q = q.filter(OpsAlert.alert_type == alert_type)
    shops, products = _shops(db), _products(db)
    rows = q.order_by(OpsAlert.alert_date.desc(), OpsAlert.id.desc()).all()
    status_order = {"open": 0, "acknowledged": 1, "in_progress": 2, "resolved": 3}
    sev_order = {"critical": 0, "warning": 1, "info": 2}
    rows.sort(key=lambda a: (status_order.get(a.status, 9), sev_order.get(a.severity, 9),
                             -a.alert_date.toordinal(), -a.id))
    return [_serialize_alert(a, shops, products) for a in rows]


def alert_summary(db: Session) -> dict[str, Any]:
    alerts = db.query(OpsAlert).all()
    out = {
        "total": len(alerts),
        "open": sum(1 for a in alerts if a.status == "open"),
        "acknowledged": sum(1 for a in alerts if a.status == "acknowledged"),
        "in_progress": sum(1 for a in alerts if a.status == "in_progress"),
        "resolved": sum(1 for a in alerts if a.status == "resolved"),
        "critical_open": sum(1 for a in alerts if a.severity == "critical" and a.status != "resolved"),
        "warning_open": sum(1 for a in alerts if a.severity == "warning" and a.status != "resolved"),
    }
    return out


def alert_detail(db: Session, alert_id: int) -> dict[str, Any]:
    alert = db.get(OpsAlert, alert_id)
    if not alert:
        raise BusinessException("预警不存在", code=404)
    events = db.query(OpsAlertEvent).filter(OpsAlertEvent.alert_id == alert.id).order_by(
        OpsAlertEvent.id.asc()).all()
    return _serialize_alert(alert, _shops(db), _products(db), events)


def transition_alert(db: Session, alert_id: int, action: str, actor: str,
                     note: str | None = None, assignee: str | None = None) -> dict[str, Any]:
    alert = db.get(OpsAlert, alert_id)
    if not alert:
        raise BusinessException("预警不存在", code=404)
    note = (note or "").strip()[:500] or None
    if action == "acknowledge":
        if alert.status == "resolved":
            raise BusinessException("预警已解决，请先重新打开")
        alert.status = "acknowledged"
        alert.assignee = alert.assignee or assignee or actor
        event = "acknowledged"
    elif action == "assign":
        if not assignee or not assignee.strip():
            raise BusinessException("请选择或填写负责人")
        alert.assignee = assignee.strip()[:64]
        if alert.status == "open":
            alert.status = "acknowledged"
        event = "assigned"
    elif action == "start":
        if alert.status == "resolved":
            raise BusinessException("预警已解决，请先重新打开")
        alert.status = "in_progress"
        alert.assignee = alert.assignee or assignee or actor
        event = "started"
    elif action == "resolve":
        if alert.status == "resolved":
            raise BusinessException("预警已经是已解决状态")
        if not note:
            raise BusinessException("请填写处理结论后再标记已解决")
        alert.status = "resolved"
        alert.resolved_at = datetime.now()
        alert.resolution_note = note
        alert.assignee = alert.assignee or assignee or actor
        event = "resolved"
    elif action == "reopen":
        if alert.status != "resolved":
            raise BusinessException("只有已解决的预警可以重新打开")
        alert.status = "open"
        alert.resolved_at = None
        alert.resolution_note = None
        event = "reopened"
    else:
        raise BusinessException("不支持的预警操作")
    db.add(OpsAlertEvent(alert_id=alert.id, action=event, actor=actor, note=note))
    db.commit()
    db.refresh(alert)
    return alert_detail(db, alert_id)


def seed_history_alerts(db: Session, anchor: date) -> int:
    """补充 2 条历史已闭环/处理中的预警，用于演示闭环状态（幂等）。"""
    shops, products = _shops(db), _products(db)
    us = next((s for s in shops.values() if s.market == "US"), None)
    shoe = next((p for p in products.values() if p.id == 1), None)
    created = 0
    older = anchor - timedelta(days=3)
    alert_no = f"ALT-{older:%Y%m%d}-late_fulfillment-{us.id if us else 0}-0"
    if not db.query(OpsAlert).filter(OpsAlert.alert_no == alert_no).first():
        a = OpsAlert(
            alert_no=alert_no, alert_date=older, shop_id=us.id if us else None,
            alert_type="late_fulfillment", severity="warning",
            title="履约超时：轻云运动 US Store 周初发货积压",
            summary="周初 US-EAST 仓出现 7 单超 SLA 未发货，已通知仓库加班处理并同步承运商揽收。",
            metric_value=7, baseline_value=3, unit="单",
            evidence_json=json.dumps({"resolved_note": "仓库已完成揽收，补发追踪号"}, ensure_ascii=False),
            status="resolved", assignee="运营-小林",
            due_date=older + timedelta(days=1),
            resolved_at=datetime.combine(older + timedelta(days=1), time(15, 20)),
            resolution_note="仓库已补发并完成揽收，超时订单全部出库；后续按日监控 US 仓 SLA。",
        )
        db.add(a); db.flush(); created += 1
        db.add_all([
            OpsAlertEvent(alert_id=a.id, action="created", actor="系统规则", note="规则自动生成"),
            OpsAlertEvent(alert_id=a.id, action="acknowledged", actor="运营-小林", note="已联系仓库核实积压"),
            OpsAlertEvent(alert_id=a.id, action="started", actor="运营-小林", note="仓库安排加班出库"),
            OpsAlertEvent(alert_id=a.id, action="resolved", actor="运营-小林", note="超时订单全部出库并补发追踪号"),
        ])
    mid = anchor - timedelta(days=1)
    alert_no2 = f"ALT-{mid:%Y%m%d}-negative_review_spike-0-1"
    if not db.query(OpsAlert).filter(OpsAlert.alert_no == alert_no2).first():
        a = OpsAlert(
            alert_no=alert_no2, alert_date=mid, product_id=1,
            alert_type="negative_review_spike", severity="warning",
            title="差评关注：轻云运动跑鞋鞋底问题开始增多",
            summary="轻云运动跑鞋 1–2 星评价中出现鞋底脱胶/开裂反馈，已转品控抽检，待确认批次范围。",
            metric_value=6, baseline_value=2, unit="条",
            evidence_json=json.dumps({"sampling": "待质检回传"}, ensure_ascii=False),
            status="in_progress", assignee="品控-阿May",
            due_date=anchor, resolution_note=None,
        )
        db.add(a); db.flush(); created += 1
        db.add_all([
            OpsAlertEvent(alert_id=a.id, action="created", actor="系统规则", note="规则自动生成"),
            OpsAlertEvent(alert_id=a.id, action="acknowledged", actor="品控-阿May", note="开始抽检在库批次"),
            OpsAlertEvent(alert_id=a.id, action="started", actor="品控-阿May", note="待供应商回复胶合工序记录"),
        ])
    db.commit()
    return created


# ---------------------------------------------------------------------------
# 每日晨报
# ---------------------------------------------------------------------------

def _alert_action(alert_type: str) -> str:
    return {
        "refund_spike": "复核近 7 日质量类售后明细，确认是否同一批次/工艺问题，评估暂停发货与退款预案。",
        "negative_review_spike": "调取差评原文与晒图，抽样质检在库及在途批次，同步更新 Listing FAQ。",
        "late_fulfillment": "联系仓库清理超 SLA 未发货订单，反馈出库时间并复核 SLA 与承运商揽收。",
        "stockout_risk": "按建议补货量发起采购审批（注意 MOQ 与交期），并核对在途 ETA。",
        "overstock_risk": "暂停补货并评估组合促销/站内活动/跨店调拨。",
        "margin_breach": "暂停该 SKU 折扣与广告放量，复核成本、达人佣金与退款损耗后重设价格底线。",
        "sales_anomaly": "检查流量、Listing 状态、库存与活动排期，确认下滑原因。",
    }.get(alert_type, "跟进处理并记录结论。")


def compute_briefing(db: Session, report_date: date | None = None) -> dict[str, Any]:
    anchor = report_date or latest_biz_date(db)
    generate_alerts(db, anchor)
    shops, products = _shops(db), _products(db)

    day_orders = _orders_between(db, anchor, anchor)
    day_sales = _sales_totals(day_orders)
    prior7 = _orders_between(db, anchor - timedelta(days=7), anchor - timedelta(days=1))
    prior_sales = _sales_totals(prior7)
    prior_avg = prior_sales["gmv_usd"] / 7 if prior_sales["gmv_usd"] else 0
    gmv_delta = _pct(day_sales["gmv_usd"], prior_avg)

    win7 = (anchor - timedelta(days=6), anchor)
    prev7 = (anchor - timedelta(days=13), anchor - timedelta(days=7))
    cur_orders = _orders_between(db, *win7)
    prev_orders = _orders_between(db, *prev7)
    cur_sales = _sales_totals(cur_orders); prev_sales = _sales_totals(prev_orders)
    cur_as = _after_sales_between(db, *win7); prev_as = _after_sales_between(db, *prev7)
    cur_ref = _refund_totals(cur_as); prev_ref = _refund_totals(prev_as)
    cur_refund_rate = cur_ref["refund_usd"] / cur_sales["gmv_usd"] * 100 if cur_sales["gmv_usd"] else 0
    prev_refund_rate = prev_ref["refund_usd"] / prev_sales["gmv_usd"] * 100 if prev_sales["gmv_usd"] else 0

    cur_reviews = _reviews_between(db, *win7); prev_reviews = _reviews_between(db, *prev7)
    cur_neg = sum(1 for r in cur_reviews if r.rating <= 2)
    prev_neg = sum(1 for r in prev_reviews if r.rating <= 2)
    cur_neg_rate = cur_neg / len(cur_reviews) * 100 if cur_reviews else 0
    prev_neg_rate = prev_neg / len(prev_reviews) * 100 if prev_reviews else 0

    fulfill = fulfillment_overview(db, 7)
    profit = profit_analysis(db, 7)
    after = after_sales_analysis(db, 7)

    alerts = list_alerts(db)
    alert_summary_ = alert_summary(db)
    priority_alerts = [a for a in alerts if a["status"] != "resolved"][:6]

    # 近 7 日 Top 商品
    product_gmv: dict[int, dict[str, Any]] = {}
    for o in cur_orders:
        if o.status == "CANCELLED":
            continue
        p = products.get(o.product_id)
        row = product_gmv.setdefault(o.product_id, {
            "product_id": o.product_id, "product_name": p.name if p else str(o.product_id),
            "gmv_usd": 0.0, "units": 0, "orders": 0,
        })
        row["gmv_usd"] += _usd(o.total_amount, o.fx_rate_to_usd)
        row["units"] += int(o.quantity or 0)
        row["orders"] += 1
    top_products = sorted(product_gmv.values(), key=lambda x: -x["gmv_usd"])[:4]
    for r in top_products:
        r["gmv_usd"] = round(r["gmv_usd"], 2)
    refund_by_product: dict[int, float] = defaultdict(float)
    for a in cur_as:
        refund_by_product[a.product_id] += _usd(a.refund_amount, a.fx_rate_to_usd)
    for r in top_products:
        r["refund_usd"] = round(refund_by_product.get(r["product_id"], 0.0), 2)

    # 店铺分布
    shop_rows = []
    for s in shops.values():
        so = [o for o in day_orders if o.shop_id == s.id]
        ss = _sales_totals(so)
        ps = [o for o in prior7 if o.shop_id == s.id]
        pss = _sales_totals(ps)
        pavg = pss["gmv_usd"] / 7 if pss["gmv_usd"] else 0
        shop_rows.append({
            "shop_id": s.id, "shop_name": s.name, "market": s.market,
            "gmv_usd": ss["gmv_usd"], "orders": ss["orders"],
            "delta_pct": _pct(ss["gmv_usd"], pavg),
        })

    kpis = [
        {"key": "gmv", "label": "昨日 GMV", "value": round(day_sales["gmv_usd"], 2), "unit": "USD",
         "format": "money", "delta_pct": gmv_delta,
         "hint": f"前 7 日均值 ${prior_avg:,.0f}"},
        {"key": "orders", "label": "昨日订单", "value": day_sales["orders"], "unit": "单", "format": "int",
         "delta_pct": _pct(day_sales["orders"], prior_sales["orders"] / 7),
         "hint": f"AOV ${day_sales['aov_usd']:.2f}"},
        {"key": "refund_rate", "label": "近 7 日退款率", "value": round(cur_refund_rate, 2), "unit": "%",
         "format": "pct", "delta_pct": round(cur_refund_rate - prev_refund_rate, 2),
         "hint": f"前 7 日 {prev_refund_rate:.2f}% · 退款 ${cur_ref['refund_usd']:,.0f}",
         "tone": "danger" if cur_refund_rate >= prev_refund_rate * 1.35 else ""},
        {"key": "negative_rate", "label": "近 7 日负评率", "value": round(cur_neg_rate, 1), "unit": "%",
         "format": "pct", "delta_pct": round(cur_neg_rate - prev_neg_rate, 1),
         "hint": f"负评 {cur_neg} / {len(cur_reviews)} 条 · 前 7 日 {prev_neg_rate:.1f}%",
         "tone": "warning" if cur_neg_rate >= prev_neg_rate * 1.4 else ""},
        {"key": "on_time", "label": "近 7 日及时发货率", "value": fulfill["kpis"]["on_time_rate_pct"],
         "unit": "%", "format": "pct", "hint": f"超 SLA 未发货 {fulfill['kpis']['overdue_unshipped']} 单",
         "tone": "warning" if fulfill["kpis"]["on_time_rate_pct"] < 90 else ""},
        {"key": "net_profit", "label": "近 7 日净利", "value": profit["summary"]["net_profit_usd"],
         "unit": "USD", "format": "money", "hint": f"净利率 {profit['summary']['net_margin_pct']}% · 广告 ${profit['summary']['ad_spend_usd']:,.0f}",
         "tone": "danger" if profit["summary"]["net_margin_pct"] < 0 else ""},
        {"key": "stock_risk", "label": "库存风险 SKU", "value": fulfill["kpis"]["inventory_critical"] + fulfill["kpis"]["inventory_warning"],
         "unit": "个", "format": "int", "hint": f"缺货高风险 {fulfill['kpis']['inventory_critical']} · 积压 {fulfill['kpis']['inventory_overstock']}",
         "tone": "warning" if fulfill["kpis"]["inventory_critical"] else ""},
        {"key": "open_alerts", "label": "待处理预警", "value": alert_summary_["open"] + alert_summary_["acknowledged"] + alert_summary_["in_progress"],
         "unit": "条", "format": "int", "hint": f"严重未解决 {alert_summary_['critical_open']} 条",
         "tone": "danger" if alert_summary_["critical_open"] else ""},
    ]

    sections = [
        {
            "key": "sales", "title": "销售表现",
            "tone": "info",
            "points": [
                f"昨日 GMV ${day_sales['gmv_usd']:,.2f}、订单 {day_sales['orders']} 单、AOV ${day_sales['aov_usd']:.2f}；GMV 较前 7 日均值 {gmv_delta:+.1f}%。" if gmv_delta is not None else f"昨日 GMV ${day_sales['gmv_usd']:,.2f}、订单 {day_sales['orders']} 单。",
                "分店铺：" + "；".join(
                    f"{r['shop_name']} ${r['gmv_usd']:,.0f}（{r['orders']} 单，较前 7 日均值 {r['delta_pct']:+.0f}%）" if r["delta_pct"] is not None else f"{r['shop_name']} ${r['gmv_usd']:,.0f}（{r['orders']} 单）"
                    for r in shop_rows
                ),
                "近 7 日 GMV Top：" + "、".join(
                    f"{r['product_name']} ${r['gmv_usd']:,.0f}（{r['units']} 件）" for r in top_products[:3]
                ),
            ],
        },
        {
            "key": "after_sales", "title": "售后与质量",
            "tone": "danger" if cur_refund_rate >= prev_refund_rate * 1.35 else "warning",
            "points": [
                f"近 7 日售后 {cur_ref['requests']} 单、退款 ${cur_ref['refund_usd']:,.2f}，退款率 {cur_refund_rate:.2f}%（前 7 日 {prev_refund_rate:.2f}%）。",
                "售后原因 Top：" + "、".join(f"{r['label']} {r['count']} 单（${r['refund_usd']:,.0f}）" for r in after["by_reason"][:3]),
                f"待处理售后 {after['kpis']['pending_count']} 单；质量问题集中在轻云运动跑鞋鞋底胶合/开裂相关反馈。",
            ],
        },
        {
            "key": "reviews", "title": "评价与口碑",
            "tone": "danger" if cur_neg_rate >= prev_neg_rate * 1.4 else "info",
            "points": [
                f"近 7 日新增评价 {len(cur_reviews)} 条，其中 1–2 星负评 {cur_neg} 条（{cur_neg_rate:.1f}%；前 7 日 {prev_neg} 条 / {prev_neg_rate:.1f}%）。",
                "负评主要集中：轻云运动跑鞋「鞋底脱胶 / 开胶 / 开裂 / 鞋面分离」，以及少量尺码偏大与鞋垫偏硬反馈；可到「差评主题」页查看 LLM 自动聚类。",
                "建议把鞋类负评原文同步给品控与供应商，优先核对近两批大货的胶合工序。",
            ],
        },
        {
            "key": "profit", "title": "利润与定价",
            "tone": "danger" if profit["summary"]["below_floor_count"] else "warning",
            "points": [
                f"近 7 日净利 ${profit['summary']['net_profit_usd']:,.2f}，净利率 {profit['summary']['net_margin_pct']}%；广告花费 ${profit['summary']['ad_spend_usd']:,.2f}、退款损失 ${profit['summary']['refund_usd']:,.2f}。",
                f"低于底线 SKU {profit['summary']['below_floor_count']} 个、低于目标 SKU {profit['summary']['below_target_count']} 个；优先复核 "
                + "、".join(r["product_name"] for r in profit["products"] if r["status"] == "critical")[:60] + "。",
            ],
        },
        {
            "key": "fulfillment", "title": "履约与库存",
            "tone": "danger" if fulfill["kpis"]["overdue_unshipped"] >= 10 else "warning",
            "points": [
                f"近 7 日及时发货率 {fulfill['kpis']['on_time_rate_pct']}%（超 SLA 未发货 {fulfill['kpis']['overdue_unshipped']} 单），平均发货 {fulfill['kpis']['avg_ship_hours']} 小时、平均签收 {fulfill['kpis']['avg_delivery_days']} 天。",
                f"库存：缺货高风险 {fulfill['kpis']['inventory_critical']} 个 SKU、补货预警 {fulfill['kpis']['inventory_warning']} 个、积压 {fulfill['kpis']['inventory_overstock']} 个。",
                "风险 Top：" + "；".join(
                    f"{r['product_name']}（{r['market']}）可售 {r['cover_days']} 天" for r in fulfill["inventory"][:3]
                ),
            ],
        },
    ]

    actions = []
    seen_types = set()
    for a in priority_alerts:
        t = a["alert_type"]
        if t in seen_types:
            continue
        seen_types.add(t)
        actions.append({
            "alert_id": a["id"], "alert_type": t,
            "title": a["title"], "severity": a["severity"],
            "action": _alert_action(t),
        })
        if len(actions) >= 5:
            break
    if not actions:
        actions.append({"alert_id": None, "alert_type": "routine", "title": "日常巡检",
                        "severity": "info", "action": "暂无高优先级异常，按计划跟踪售后、库存与履约。"})

    # 图表数据：近 14 天销售趋势与负评趋势，统一按业务日锚点倒推
    trend_start = anchor - timedelta(days=13)
    sales_by_day: dict[str, dict[str, Any]] = {
        (trend_start + timedelta(days=i)).isoformat(): {"date": (trend_start + timedelta(days=i)).isoformat(),
                                                         "gmv_usd": 0.0, "orders": 0}
        for i in range(14)
    }
    for o in _orders_between(db, trend_start, anchor):
        if o.status == "CANCELLED":
            continue
        row = sales_by_day.get(str(o.order_date)[:10])
        if row is not None:
            row["gmv_usd"] += _usd(o.total_amount, o.fx_rate_to_usd)
            row["orders"] += 1
    sales_trend = [
        {**sales_by_day[key], "gmv_usd": round(sales_by_day[key]["gmv_usd"], 2)}
        for key in sorted(sales_by_day)
    ]

    reviews_by_day: dict[str, dict[str, int]] = {
        (trend_start + timedelta(days=i)).isoformat(): {"total": 0, "negative": 0}
        for i in range(14)
    }
    for r in _reviews_between(db, trend_start, anchor):
        row = reviews_by_day.get(str(r.created_date)[:10])
        if row is not None:
            row["total"] += 1
            if r.rating <= 2:
                row["negative"] += 1
    review_trend = [
        {"date": key, "total": row["total"], "negative": row["negative"],
         "negative_rate_pct": round(row["negative"] / row["total"] * 100, 1) if row["total"] else 0.0}
        for key, row in sorted(reviews_by_day.items())
    ]

    headline = (
        f"昨日 GMV ${day_sales['gmv_usd']:,.0f}（较前 7 日均值 {gmv_delta:+.1f}%，"
        f"订单 {day_sales['orders']} 单）；近 7 日退款率 {cur_refund_rate:.2f}%、负评率 {cur_neg_rate:.1f}%，"
        f"待处理预警 {alert_summary_['open'] + alert_summary_['acknowledged'] + alert_summary_['in_progress']} 条。"
        if gmv_delta is not None else
        f"昨日 GMV ${day_sales['gmv_usd']:,.0f}；近 7 日退款率 {cur_refund_rate:.2f}%，待处理预警 "
        f"{alert_summary_['open'] + alert_summary_['acknowledged'] + alert_summary_['in_progress']} 条。"
    )
    content = {
        "report_date": anchor.isoformat(),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "data_source": "拟真数据集（TikTok Shop API 未接入）",
        "headline": headline,
        "kpis": kpis,
        "sections": sections,
        "actions": actions,
        "alert_summary": alert_summary_,
        "top_alerts": priority_alerts,
        "top_products": top_products,
        "after_sales_top_reasons": after["by_reason"][:5],
        "chart_version": 1,
        "sales_trend": sales_trend,
        "shop_split": shop_rows,
        "review_trend": review_trend,
        "cost_breakdown": profit["cost_breakdown"],
        "profit_summary": profit["summary"],
        "fulfillment_trend": fulfill["trend"],
    }
    return content


def get_briefing(db: Session, report_date: date | None = None, refresh: bool = False) -> dict[str, Any]:
    anchor = report_date or latest_biz_date(db)
    existing = db.query(OpsBriefing).filter(OpsBriefing.briefing_date == anchor).first()
    if existing and not refresh:
        try:
            cached = json.loads(existing.content_json)
            # 缺少新版图表字段的旧缓存需要重新生成，避免前端图表空白
            if cached.get("chart_version") == 1:
                return cached
        except Exception:
            pass
    content = compute_briefing(db, anchor)
    if existing:
        existing.content_json = json.dumps(content, ensure_ascii=False)
        existing.generated_at = datetime.now()
    else:
        db.add(OpsBriefing(briefing_date=anchor,
                           content_json=json.dumps(content, ensure_ascii=False),
                           generated_at=datetime.now()))
    db.commit()
    return content


# ---------------------------------------------------------------------------
# 飞书推送（未授权 stub）
# ---------------------------------------------------------------------------

def push_feishu(db: Session, target_type: str = "briefing", target_id: str | None = None,
                report_date: date | None = None, alert_id: int | None = None) -> dict[str, Any]:
    """记录一次飞书推送尝试；未配置授权时不发送任何真实消息。"""
    if target_type == "alert" and alert_id:
        alert = db.get(OpsAlert, alert_id)
        if not alert:
            raise BusinessException("预警不存在", code=404)
        title = f"预警推送：{alert.title}"
    else:
        anchor = report_date or latest_biz_date(db)
        brief = get_briefing(db, anchor)
        title = f"每日晨报 {anchor.isoformat()}"
    message = "飞书授权未接入，未发送任何消息"
    log = OpsPushLog(
        channel="feishu", target_type=target_type, target_id=str(target_id or ""),
        title=title[:120], status="blocked_unconfigured", message=message,
        payload_json=json.dumps({"connected": False}, ensure_ascii=False),
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"connected": False, "sent": False, "channel": "feishu",
            "message": message, "log_id": log.id, "status": "blocked_unconfigured"}
