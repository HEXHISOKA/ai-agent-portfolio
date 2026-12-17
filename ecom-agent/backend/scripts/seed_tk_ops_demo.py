"""生成 TikTok Shop 店铺运营拟真数据（多店铺/多市场、订单、售后、评价、成本、库存、广告）。

字段概念参照 TikTok Shop Partner API（订单状态、售后类型/状态、评价、Affiliate/Content 指标）；
全部为离线拟真数据，不调用/不冒充 TikTok 真实接口。
锚定业务日：2026-12-16（数据覆盖 2026-11-17 ~ 2026-12-16，共 30 天）。

商品目录 tk_products 由 scripts/migrate_legacy_to_tk.py 迁移生成，本脚本只重建 30 天运营拟真表，
不会重建或删除 tk_products；重跑会重置 tk_orders / tk_reviews 等模拟数据（已迁移的旧数据需另行保留时先备份）。
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, engine, SessionLocal
from app.models.ops import (
    TkShop, TkProduct, TkProductCost, TkOrder, TkAfterSale, TkReview, TkInventory,
    TkAdSpend, OpsAlert, OpsAlertEvent, OpsBriefing, OpsPushLog,
)

ANCHOR = date(2026, 12, 16)
START = ANCHOR - timedelta(days=29)
REF = datetime.combine(ANCHOR, time(23, 59, 59))
RNG = random.Random(20261217)

# 商品 USD 售价、成本、供应商、物流和利润参数（按商品 id）
# (supplier, purchase, first_leg, packaging, fulfillment, platform, payment, affiliate,
#  target_margin, min_margin, list_price_usd, lead_time, moq)
COST_CFG = {
    1: ("恒达鞋业", 15.80, 3.20, 0.80, 5.40, 0.08, 0.02, 0.10, 0.18, 0.06, 39.99, 18, 200),
    2: ("织云服饰", 4.20, 1.20, 0.35, 3.80, 0.08, 0.02, 0.10, 0.18, 0.06, 15.99, 14, 100),
    3: ("声悦电子", 12.50, 2.20, 0.70, 4.30, 0.08, 0.02, 0.10, 0.18, 0.06, 35.99, 15, 100),
    4: ("优家日用品", 4.60, 1.50, 0.50, 4.20, 0.08, 0.02, 0.10, 0.18, 0.06, 19.99, 12, 100),
    5: ("行者箱包", 10.80, 2.80, 1.00, 5.60, 0.08, 0.02, 0.10, 0.18, 0.06, 29.99, 20, 100),
    6: ("利刃五金", 7.60, 2.00, 0.80, 5.00, 0.08, 0.02, 0.10, 0.18, 0.06, 26.99, 18, 80),
    7: ("童趣玩具", 5.40, 1.80, 0.75, 4.50, 0.08, 0.02, 0.10, 0.18, 0.06, 22.99, 16, 100),
    8: ("净洁日化", 3.20, 2.40, 0.50, 6.20, 0.08, 0.02, 0.10, 0.18, 0.06, 14.99, 22, 150),
    9: ("素颜美妆", 2.80, 1.00, 0.35, 3.30, 0.08, 0.02, 0.10, 0.18, 0.06, 15.99, 15, 150),
    10: ("极客外设", 18.00, 3.20, 1.20, 5.80, 0.08, 0.02, 0.10, 0.18, 0.06, 52.99, 16, 80),
    11: ("动力运动", 6.80, 3.20, 0.50, 7.20, 0.08, 0.02, 0.10, 0.18, 0.06, 24.99, 18, 100),
    12: ("厨匠工贸", 11.20, 3.60, 1.00, 6.60, 0.08, 0.02, 0.10, 0.18, 0.06, 39.99, 20, 60),
    13: ("织云服饰", 3.80, 1.10, 0.30, 3.40, 0.08, 0.02, 0.10, 0.18, 0.06, 16.99, 14, 120),
    14: ("安芯电工", 4.90, 1.50, 0.50, 4.00, 0.08, 0.02, 0.10, 0.18, 0.06, 17.99, 16, 100),
    15: ("眠趣家居", 7.50, 2.80, 0.90, 6.80, 0.08, 0.02, 0.10, 0.18, 0.06, 29.99, 20, 100),
    16: ("极客外设", 5.90, 1.40, 0.45, 3.60, 0.08, 0.02, 0.10, 0.18, 0.06, 19.99, 15, 120),
    17: ("行者箱包", 5.80, 1.70, 0.55, 4.00, 0.08, 0.02, 0.10, 0.18, 0.06, 21.99, 16, 100),
    18: ("齿悦个护", 9.80, 2.00, 0.70, 4.40, 0.08, 0.02, 0.10, 0.18, 0.06, 32.99, 18, 80),
    19: ("拾光照明", 5.60, 1.60, 0.55, 4.10, 0.08, 0.02, 0.10, 0.18, 0.06, 21.99, 16, 100),
    20: ("暖冬服饰", 24.50, 4.00, 1.00, 6.50, 0.08, 0.02, 0.10, 0.18, 0.06, 62.99, 25, 60),
}
SKU = {pid: f"QY-{pid:02d}-{name[:2]}" for pid, cfg in COST_CFG.items() for name in [cfg[0]]}
SKU = {1: "QY-01-SHOE", 2: "QY-02-TEE", 3: "QY-03-EARB", 4: "QY-04-BTL", 5: "QY-05-BAG",
       6: "QY-06-KNF", 7: "QY-07-BLK", 8: "QY-08-LDY", 9: "QY-09-SPF", 10: "QY-10-KEY",
       11: "QY-11-MAT", 12: "QY-12-WOK", 13: "QY-13-SRT", 14: "QY-14-PWR", 15: "QY-15-PIL",
       16: "QY-16-MSE", 17: "QY-17-SHG", 18: "QY-18-TBR", 19: "QY-19-LMP", 20: "QY-20-JKT"}

POPULARITY = {1: 24, 3: 13, 2: 10, 13: 8, 4: 7, 5: 6, 11: 5, 8: 5, 10: 4, 9: 4,
              12: 4, 14: 4, 16: 4, 17: 4, 18: 4, 19: 3, 6: 3, 7: 3, 15: 3, 20: 2}

US_REGIONS = ["CA", "TX", "NY", "FL", "IL", "WA", "GA", "AZ", "NJ", "OH"]
UK_REGIONS = ["London", "Manchester", "Birmingham", "Leeds", "Glasgow", "Bristol", "Liverpool"]
US_CARRIERS = ["USPS", "UPS", "FedEx"]
UK_CARRIERS = ["Royal Mail", "Evri", "DPD"]

# ---------------------------------------------------------------- 商品评价模板
SHOE_SOLE_DEFECT = [
    "The sole started separating from the upper after about two weeks. Glue failed along the toe area.",
    "Wore them three times and the outsole is already peeling away from the shoe.",
    "Both shoes are opening up where the sole meets the upper - clearly a bonding defect.",
    "A long crack appeared on the side of the sole after a week, water gets in now.",
    "The toe box is lifting and the sole is coming loose on the right shoe.",
    "After one wash the sole edges are detaching and curling up.",
    "Sole split open at the front after five days, totally unwearable.",
    "The upper and sole are coming apart - looks like the adhesive gave up.",
    "Glue residue is visible and the bottom layer is separating after short use.",
    "Cracking along the midsole and the sole is flapping when I walk.",
    "The shoe opened at the seam between sole and mesh upper within two weeks.",
    "Not even a month and the sole is separating at the heel; very poor quality.",
    "The front of the shoe is gaping open and the sole is peeling off.",
    "Outsole cracked and detached on one side after ten days of light wear.",
]

NEG_BY_PID = {
    1: [
        ("sole", SHOE_SOLE_DEFECT[0]),
        ("size", "Runs much larger than the size chart; had to reorder a full size down."),
        ("comfort", "The insole is rock hard and rubs against my heel after 20 minutes."),
    ],
    2: [
        ("fabric", "Shrank two sizes after the first cold wash, unwearable now."),
        ("fabric", "Color faded badly after one wash and the fabric feels very thin."),
        ("size", "Ordered my usual size but the shoulders are way too narrow."),
        ("seam", "Loose threads and a seam came undone after two wears."),
    ],
    3: [
        ("function", "Left earbud stopped working after three days, no sound at all."),
        ("function", "Battery drains in less than an hour even when not in use."),
        ("function", "Bluetooth keeps dropping every few minutes on my phone."),
        ("packaging", "Charging case arrived scratched and the lid is loose."),
    ],
    4: [
        ("packaging", "The bottle arrived dented and the lid leaks water into my bag."),
        ("function", "Does not keep drinks hot for more than two hours."),
        ("smell", "Strong plastic smell inside even after washing several times."),
    ],
    5: [
        ("function", "The main zipper broke on the second day."),
        ("seam", "Strap stitching came loose and the bag is hanging by a thread."),
        ("size", "Smaller than expected, barely fits a 13-inch laptop."),
    ],
    6: [
        ("function", "One blade has a visible chip and the handle feels loose."),
        ("quality", "A rust spot appeared after the first wash."),
    ],
    7: [
        ("packaging", "Missing several pieces from the set, cannot finish the model."),
        ("smell", "Strong chemical smell out of the box, had to air it out for days."),
        ("quality", "Some pieces have sharp edges, not suitable for small kids."),
    ],
    8: [
        ("packaging", "Bottle leaked in transit and half the liquid was gone."),
        ("function", "Did not remove stains at all compared to my old detergent."),
        ("smell", "Overpowering fragrance that lingers on clothes."),
    ],
    9: [
        ("function", "Broke me out on the cheeks after two days."),
        ("function", "Leaves a heavy white cast and feels greasy."),
        ("smell", "Fragrance is too strong for sensitive skin."),
    ],
    10: [
        ("function", "Several keys stopped registering after one week."),
        ("function", "Bluetooth mode has noticeable lag when typing."),
        ("quality", "Keycaps started fading and one switch feels mushy."),
    ],
    11: [
        ("smell", "Strong rubber smell that does not go away after airing out."),
        ("function", "Too thin, my knees hurt during planks."),
        ("quality", "Edges are curling up and started tearing at the corner."),
    ],
    12: [
        ("quality", "Coating scratched off after using a metal spatula once."),
        ("function", "Handle became loose after the second wash."),
    ],
    13: [
        ("size", "Label size is off - XL fits like a medium."),
        ("seam", "Seam split at the back after one run."),
        ("fabric", "Fabric is much thinner than photos and slightly see-through."),
    ],
    14: [
        ("function", "One switch is stuck and will not pop back up."),
        ("function", "One of the sockets has no power."),
    ],
    15: [
        ("function", "Flattened within two weeks, no support left."),
        ("smell", "Chemical smell that I cannot sleep on."),
    ],
    16: [
        ("function", "Cursor jumps around randomly and clicks by itself."),
        ("function", "Double clicks on single press after a few days."),
        ("quality", "Battery door is loose and falls off when moving the mouse."),
    ],
    17: [
        ("seam", "Shoulder strap seam opened after less than a month."),
        ("function", "Zipper gets stuck halfway every time."),
        ("fabric", "Color is much darker than the listing photos."),
    ],
    18: [
        ("function", "Charging base stopped working after two weeks."),
        ("quality", "Bristles are too hard and the motor feels weak."),
    ],
    19: [
        ("function", "Light flickers constantly on the lowest brightness."),
        ("function", "Button is loose and switches modes by itself."),
    ],
    20: [
        ("fabric", "Filling is uneven, one sleeve is much thicker than the other."),
        ("function", "Zipper broke on the first wear."),
        ("size", "Sleeves are too short and the jacket feels very thin."),
    ],
}
NEG_BY_PID[1].extend([("sole", text) for text in SHOE_SOLE_DEFECT[1:]])

POS_BY_PID = {
    1: ["Very light and comfortable for daily runs, great value.", "Great fit and nice cushioning, arrived earlier than expected.", "Looks just like the photos, my second pair already."],
    2: ["Soft cotton and true to size, will buy more colors.", "Good basic tee, wash cold and it holds shape well."],
    3: ["Noise cancelling works well and battery lasts all day.", "Pairing was easy and sound is clear for calls."],
    4: ["Keeps my coffee warm for hours and does not leak.", "Nice finish and easy to clean."],
    5: ["Comfortable straps and enough pockets for school.", "Sturdy backpack, my kid loves it."],
    6: ["Sharp and well balanced set, good value.", "Handles feel solid and the block is handy."],
    7: ["My kid spent hours building with this, pieces fit well.", "Bright colors and good instructions."],
    8: ["Clothes smell fresh and stains come out easily.", "Good value for a big bottle."],
    9: ["Lightweight and absorbs quickly without feeling greasy.", "Works well for daily outdoor use."],
    10: ["Clicky keys and solid build for the price.", "Typing feels great, wired and wireless both work."],
    11: ["Good thickness and grip, does not slide on hardwood.", "Nice size for home workouts."],
    12: ["Heats evenly and feels heavy duty.", "Easy to clean and handle stays cool."],
    13: ["Light, breathable and dries fast after runs.", "True to size and comfortable for workouts."],
    14: ["Handy layout with enough outlets and long cord.", "Switches feel solid and charge fast."],
    15: ["Supportive and comfortable for side sleepers.", "Good shape retention so far."],
    16: ["Very quiet clicks and comfortable for long days.", "Connects fast and works on multiple devices."],
    17: ["Roomy and matches the photos, good daily bag.", "Nice canvas quality and sturdy straps."],
    18: ["Cleans well and the timer is convenient.", "Battery lasts over two weeks per charge."],
    19: ["Soft light with three brightness levels.", "Compact size, works well on my desk."],
    20: ["Warm for autumn mornings and packs small.", "Lightweight but keeps me warm on walks."],
}

AS_REASONS = {
    "QUALITY_ISSUE": [
        "Sole separating from upper after short wear",
        "Glue failed at toe area",
        "Sole cracked and water gets in",
        "Item stopped working after a few uses",
        "Product arrived damaged and defective",
        "Fabric seam came apart after one wash",
    ],
    "SIZE_ISSUE": ["Runs too large", "Runs too small", "Size chart is inaccurate"],
    "NOT_AS_DESCRIBED": ["Color does not match photos", "Material thinner than described"],
    "DAMAGED_PACKAGING": ["Outer box crushed", "Bottle leaked during shipping"],
    "LOGISTICS_DELAY": ["Package arrived later than promised", "Tracking not updated for a week"],
    "NO_LONGER_NEEDED": ["Changed my mind", "Ordered the wrong item by mistake"],
    "WRONG_ITEM": ["Received a different color"],
}


def sku_for(pid: int) -> str:
    return SKU[pid]


def local_price(usd: float, shop_market: str, currency: str) -> float:
    if currency == "USD":
        return round(usd, 2)
    # GBP 折算后取零售尾数 .99
    gbp = usd / 1.27
    return round(max(4.99, math.floor(gbp) - 0.01 if gbp - math.floor(gbp) >= 0.4 else math.floor(gbp) + 0.99), 2)


def compute_discount_rate(market: str) -> float:
    r = RNG.random()
    if market == "UK":
        if r < 0.42:
            return 0.0
        if r < 0.75:
            return RNG.choice([0.10, 0.12])
        if r < 0.93:
            return 0.18
        return 0.25
    if r < 0.50:
        return 0.0
    if r < 0.78:
        return RNG.choice([0.08, 0.10])
    if r < 0.94:
        return 0.15
    return 0.22


def pick_product() -> int:
    pids = list(POPULARITY)
    weights = [POPULARITY[p] for p in pids]
    return RNG.choices(pids, weights=weights, k=1)[0]


def seed_days_counts(shop_market: str):
    factor_weekday = {0: 0.94, 1: 0.96, 2: 0.98, 3: 1.02, 4: 1.12, 5: 1.2, 6: 1.08}
    rows = []
    total_days = (ANCHOR - START).days + 1
    for i in range(total_days):
        d = START + timedelta(days=i)
        trend = 0.9 + 0.2 * i / (total_days - 1)
        base = 31 if shop_market == "US" else 11
        count = int(round(base * trend * factor_weekday[d.weekday()] * RNG.uniform(0.9, 1.1)))
        if d == ANCHOR and shop_market == "UK":
            count = int(round(count * 0.5))  # 最后一个业务日 UK 流量下滑
        rows.append((d, max(3, count)))
    return rows


def make_review_content(pid: int, rating: int, shop_market: str, recent: bool) -> str:
    if rating <= 2:
        pool = NEG_BY_PID.get(pid) or [("function", "Stopped working after a few days.")]
        themes = [t for t, _ in pool]
        if pid == 1 and recent:
            sole_texts = [t for th, t in pool if th == "sole"]
            others = [(th, t) for th, t in pool if th != "sole"]
            if RNG.random() < 0.68:
                return RNG.choice(sole_texts)
            return RNG.choice(others)[1]
        return RNG.choice(pool)[1]
    if rating == 3:
        return RNG.choice([
            "Item is okay for the price, nothing special.",
            "Arrived fine but quality is average overall.",
            "Decent, though I expected slightly better finish.",
        ])
    positives = POS_BY_PID.get(pid, ["Good product, arrived on time and matched the listing."])
    return RNG.choice(positives)


def main() -> None:
    db = SessionLocal()
    try:
        products = db.query(TkProduct).order_by(TkProduct.id).all()
        if len(products) < 20:
            raise SystemExit("需要先在 tk_products 中有 20 条商品目录数据（运行 scripts/migrate_legacy_to_tk.py 或保留已有目录）")
        # 清理旧模拟表（保留统一商品目录 tk_products）
        for model in [TkAdSpend, OpsPushLog, OpsBriefing, OpsAlertEvent, OpsAlert,
                      TkReview, TkAfterSale, TkOrder, TkInventory, TkProductCost, TkShop]:
            model.__table__.drop(bind=engine, checkfirst=True)
        Base.metadata.create_all(bind=engine)

        shops = [TkShop(code="US", name="轻云运动 US Store", market="US", currency="USD",
                        fx_rate_to_usd=Decimal("1.0000"), timezone="America/Los_Angeles", status="active"),
                 TkShop(code="UK", name="轻云生活 UK Store", market="UK", currency="GBP",
                        fx_rate_to_usd=Decimal("1.2700"), timezone="Europe/London", status="active")]
        db.add_all(shops)
        db.flush()
        us_shop, uk_shop = shops

        for p in products:
            cfg = COST_CFG[p.id]
            db.add(TkProductCost(
                product_id=p.id, sku=sku_for(p.id), supplier=cfg[0],
                purchase_cost=Decimal(str(cfg[1])), first_leg_cost=Decimal(str(cfg[2])),
                packaging_cost=Decimal(str(cfg[3])), fulfillment_cost=Decimal(str(cfg[4])),
                platform_fee_rate=Decimal(str(cfg[5])), payment_fee_rate=Decimal(str(cfg[6])),
                affiliate_rate=Decimal(str(cfg[7])), target_margin_rate=Decimal(str(cfg[8])),
                min_margin_rate=Decimal(str(cfg[9])), list_price_usd=Decimal(str(cfg[10])),
                lead_time_days=cfg[11], moq=cfg[12],
            ))

        # ---------------- 订单
        all_orders = []
        order_seq = 0
        for shop in (us_shop, uk_shop):
            fx = Decimal(str(shop.fx_rate_to_usd))
            for d, count in seed_days_counts(shop.market):
                for _ in range(count):
                    order_seq += 1
                    pid = pick_product()
                    p = next(x for x in products if x.id == pid)
                    cfg = COST_CFG[pid]
                    list_local = local_price(cfg[10], shop.market, shop.currency)
                    hour, minute = RNG.randint(0, 23), RNG.randint(0, 59)
                    order_time = datetime.combine(d, time(hour, minute, RNG.randint(0, 59)))
                    qty = 2 if (pid in (2, 8, 9, 13) and RNG.random() < 0.18) else 1
                    disc_rate = compute_discount_rate(shop.market)
                    unit_after = round(list_local * (1 - disc_rate), 2)
                    subtotal = round(unit_after * qty, 2)
                    discount_amount = round((list_local - unit_after) * qty, 2)
                    shipping_fee = 0.0 if (subtotal >= 25 or RNG.random() < 0.72) else (4.99 if shop.market == "US" else 3.99)
                    total = round(subtotal + shipping_fee, 2)
                    is_aff = 1 if RNG.random() < 0.24 else 0
                    aff_fee = round(subtotal * cfg[7], 2) if is_aff else 0.0

                    paid = order_time + timedelta(minutes=RNG.randint(1, 9))
                    ship_by = paid + timedelta(hours=24)
                    cancelled = RNG.random() < 0.028
                    if d >= ANCHOR - timedelta(days=1) and pid in (1, 3) and RNG.random() < 0.025:
                        cancelled = True
                    shipped_at = delivered_at = cancelled_at = None
                    cancel_reason = None
                    tracking_no = carrier = None
                    status = "CANCELLED"

                    if cancelled:
                        cancelled_at = paid + timedelta(minutes=RNG.randint(2, 60))
                        cancel_reason = RNG.choice(["Buyer cancelled", "Payment failed", "Out of stock"])
                    else:
                        # 美东仓最近两日异常积压：部分订单超过 SLA 仍未发货
                        backlog = (
                            shop.market == "US"
                            and d in (ANCHOR, ANCHOR - timedelta(days=1), ANCHOR - timedelta(days=2))
                            and RNG.random() < (0.34 if d <= ANCHOR - timedelta(days=1) else 0.20)
                        )
                        if backlog:
                            shipped_at = None
                        else:
                            late_ship = RNG.random() < 0.075
                            delay_h = RNG.uniform(26, 46) if late_ship else RNG.uniform(4, 21)
                            shipped_at = paid + timedelta(hours=delay_h)
                        if shipped_at is not None:
                            carrier = RNG.choice(US_CARRIERS if shop.market == "US" else UK_CARRIERS)
                            tracking_no = f"{shop.code}{RNG.randint(10**9, 10**10 - 1)}"
                            transit_days = (RNG.randint(2, 5) if shop.market == "US" else RNG.randint(4, 7))
                            if RNG.random() < 0.07:
                                transit_days += 3
                            delivered_at = shipped_at + timedelta(days=transit_days, hours=RNG.randint(0, 12))
                            if delivered_at > REF:
                                delivered_at = None
                        if shipped_at is None or shipped_at > REF:
                            shipped_at_for_status = None
                            status = "AWAITING_SHIPMENT"
                        elif delivered_at is not None:
                            status = "COMPLETED" if (ANCHOR - delivered_at.date()).days >= 5 else "DELIVERED"
                        else:
                            status = "IN_TRANSIT"
                    order = TkOrder(
                        order_no=f"TT{shop.code}{d:%y%m%d}{order_seq:05d}",
                        shop_id=shop.id, market=shop.market, product_id=pid, sku=sku_for(pid),
                        quantity=qty, unit_price=Decimal(str(unit_after)), subtotal=Decimal(str(subtotal)),
                        discount_amount=Decimal(str(discount_amount)), shipping_fee=Decimal(str(shipping_fee)),
                        total_amount=Decimal(str(total)), currency=shop.currency, fx_rate_to_usd=fx,
                        status=status, order_date=d, order_time=order_time,
                        paid_time=None if cancelled else paid, ship_by_time=None if cancelled else ship_by,
                        shipped_at=shipped_at, delivered_at=delivered_at, cancelled_at=cancelled_at,
                        cancel_reason=cancel_reason, tracking_no=tracking_no, carrier=carrier,
                        warehouse="US-EAST / NJ" if shop.market == "US" else "UK-MAN / Manchester",
                        buyer_handle=f"tt_{shop.market.lower()}_buyer_{RNG.randint(10000, 99999)}",
                        buyer_region=RNG.choice(US_REGIONS if shop.market == "US" else UK_REGIONS),
                        is_affiliate=is_aff, affiliate_fee=Decimal(str(aff_fee)),
                    )
                    db.add(order)
                    all_orders.append(order)
        db.flush()
        print(f"orders inserted: {len(all_orders)}")

        # ---------------- 售后
        after_sales = []
        as_seq = 0
        # 最近质量问题占比高（鞋类）
        base_as_prob = {1: 0.10, 3: 0.075, 2: 0.05, 11: 0.055, 8: 0.045, 5: 0.05, 13: 0.05, 20: 0.04}
        for order in all_orders:
            if order.delivered_at is None or order.status == "CANCELLED":
                continue
            ddate = order.delivered_at.date()
            recent7 = ddate >= ANCHOR - timedelta(days=6)
            prev7 = ANCHOR - timedelta(days=13) <= ddate < ANCHOR - timedelta(days=6)
            pid = order.product_id
            if pid == 1:
                prob = 0.30 if recent7 else (0.11 if prev7 else 0.07)
            else:
                prob = base_as_prob.get(pid, 0.035)
                if recent7:
                    prob *= 1.08
            if RNG.random() >= prob:
                continue
            as_seq += 1
            if pid == 1:
                if recent7:
                    reason_code = "QUALITY_ISSUE" if RNG.random() < 0.86 else RNG.choice(["SIZE_ISSUE", "NO_LONGER_NEEDED"])
                elif prev7:
                    reason_code = "QUALITY_ISSUE" if RNG.random() < 0.5 else RNG.choice(["SIZE_ISSUE", "NOT_AS_DESCRIBED"])
                else:
                    reason_code = RNG.choice(["QUALITY_ISSUE", "SIZE_ISSUE", "NOT_AS_DESCRIBED"])
            else:
                r = RNG.random()
                if r < 0.46:
                    reason_code = "QUALITY_ISSUE"
                elif r < 0.64:
                    reason_code = "SIZE_ISSUE"
                elif r < 0.75:
                    reason_code = "NOT_AS_DESCRIBED"
                elif r < 0.86:
                    reason_code = "DAMAGED_PACKAGING"
                elif r < 0.93:
                    reason_code = "LOGISTICS_DELAY"
                elif r < 0.98:
                    reason_code = "NO_LONGER_NEEDED"
                else:
                    reason_code = "WRONG_ITEM"
            if reason_code == "QUALITY_ISSUE" and pid == 1:
                reason_text = RNG.choice(AS_REASONS["QUALITY_ISSUE"][:3])
            else:
                reason_text = RNG.choice(AS_REASONS[reason_code])
            ret_type = {
                "QUALITY_ISSUE": "RETURN_AND_REFUND",
                "SIZE_ISSUE": RNG.choice(["RETURN_AND_REFUND", "EXCHANGE"]),
                "NOT_AS_DESCRIBED": "RETURN_AND_REFUND",
                "DAMAGED_PACKAGING": RNG.choice(["REFUND", "RETURN_AND_REFUND"]),
                "LOGISTICS_DELAY": "REFUND",
                "NO_LONGER_NEEDED": "REFUND",
                "WRONG_ITEM": "RETURN_AND_REFUND",
            }[reason_code]
            created_date = min(ANCHOR, ddate + timedelta(days=RNG.randint(0, 2)))
            created_at = datetime.combine(created_date, time(RNG.randint(0, 23), RNG.randint(0, 59), RNG.randint(0, 59)))
            age_days = (ANCHOR - created_date).days
            if age_days >= 4:
                status = "REJECTED" if RNG.random() < 0.10 else "COMPLETED"
            elif age_days >= 1:
                status = RNG.choices(["PENDING_REVIEW", "BUYER_SHIPPED", "COMPLETED", "REJECTED"],
                                     weights=[45, 20, 25, 10])[0]
            else:
                status = RNG.choices(["PENDING_REVIEW", "BUYER_SHIPPED"], weights=[75, 25])[0]
            if status in ("COMPLETED", "REJECTED"):
                refund_ratio = 0.0 if status == "REJECTED" else (1.0 if reason_code != "SIZE_ISSUE" or ret_type != "EXCHANGE" else 0.0)
                if status == "COMPLETED" and reason_code == "SIZE_ISSUE" and ret_type == "EXCHANGE":
                    refund_ratio = 0.0
                refund_amount = round(float(order.total_amount) * refund_ratio, 2)
                resolved_at = created_at + timedelta(hours=RNG.randint(6, 60))
                if resolved_at > REF:
                    resolved_at = REF
            else:
                refund_amount = round(float(order.total_amount), 2)
                resolved_at = None
            db.add(TkAfterSale(
                after_sale_no=f"AS{created_date:%y%m%d}{as_seq:05d}",
                order_id=order.id, shop_id=order.shop_id, product_id=pid, sku=order.sku,
                return_type=ret_type, reason_code=reason_code, reason_text=reason_text,
                status=status, quantity=order.quantity,
                requested_amount=order.total_amount, refund_amount=Decimal(str(refund_amount)),
                currency=order.currency, fx_rate_to_usd=order.fx_rate_to_usd,
                created_date=created_date, created_at=created_at, resolved_at=resolved_at,
            ))
            after_sales.append({
                "reason_code": reason_code, "refund_amount": refund_amount,
                "fx": float(order.fx_rate_to_usd), "created_date": created_date,
                "product_id": pid, "status": status,
            })
        db.flush()
        print(f"after_sales inserted: {len(after_sales)}")

        # ---------------- 评价
        review_seq = 0
        review_count = 0
        for order in all_orders:
            if order.delivered_at is None or order.status == "CANCELLED":
                continue
            if RNG.random() > (0.56 if order.product_id == 1 else 0.27):
                continue
            ddate = order.delivered_at.date()
            review_date = min(ANCHOR, ddate + timedelta(days=RNG.randint(0, 2)))
            recent = review_date >= ANCHOR - timedelta(days=6)
            pid = order.product_id
            if pid == 1 and recent:
                rating = RNG.choices([1, 2, 3, 4, 5], weights=[24, 18, 12, 20, 26])[0]
            elif pid == 1:
                rating = RNG.choices([1, 2, 3, 4, 5], weights=[10, 10, 14, 26, 40])[0]
            else:
                rating = RNG.choices([1, 2, 3, 4, 5], weights=[5, 7, 11, 25, 52])[0]
            content = make_review_content(pid, rating, order.market, recent)
            review_seq += 1
            created_at = datetime.combine(review_date, time(RNG.randint(0, 23), RNG.randint(0, 59), RNG.randint(0, 59)))
            db.add(TkReview(
                review_no=f"RV{review_date:%y%m%d}{review_seq:05d}",
                shop_id=order.shop_id, order_id=order.id, product_id=pid, sku=order.sku,
                rating=rating, content=content, language="en", market=order.market,
                created_date=review_date, created_at=created_at,
                has_image=1 if RNG.random() < 0.12 else 0,
                helpful_count=RNG.randint(0, 14),
                reply_status=RNG.choice(["none", "none", "replied"]) if rating >= 3 else RNG.choice(["none", "replied"]),
            ))
            review_count += 1
        db.flush()
        print(f"reviews inserted: {review_count}")

        # ---------------- 广告花费（按日、按商品）
        daily_gmv = defaultdict(float)  # (date, shop_id, pid) -> usd gmv
        for order in all_orders:
            if order.status == "CANCELLED":
                continue
            key = (order.order_date, order.shop_id, order.product_id)
            daily_gmv[key] += float(order.total_amount) * float(order.fx_rate_to_usd)
        spend_rows = 0
        active_pids = {1, 2, 3, 4, 5, 8, 10, 11, 13, 18, 20}
        for (d, shop_id, pid), gmv in daily_gmv.items():
            if pid not in active_pids or gmv <= 0:
                continue
            ratio = {1: 0.085, 3: 0.07, 10: 0.06, 20: 0.09, 8: 0.04, 11: 0.055}.get(pid, 0.045)
            spend = round(gmv * ratio * RNG.uniform(0.82, 1.18), 2)
            if spend < 1:
                continue
            db.add(TkAdSpend(
                spend_date=d, shop_id=shop_id, product_id=pid,
                campaign_name=f"GMV Max | {SKU[pid]}",
                spend_usd=Decimal(str(spend)),
                attributed_gmv_usd=Decimal(str(round(spend * RNG.uniform(2.8, 4.6), 2))),
                impressions=int(spend * RNG.uniform(280, 420)),
                clicks=int(spend * RNG.uniform(3.2, 5.8)),
                ad_orders=int(spend * RNG.uniform(0.6, 1.2)),
            ))
            spend_rows += 1
        db.flush()
        print(f"ad_spend inserted: {spend_rows}")

        # ---------------- 库存（当前快照）
        # 近 7 日平均日销量（件）
        sales7 = defaultdict(int)
        for order in all_orders:
            if order.status == "CANCELLED":
                continue
            if order.order_date >= ANCHOR - timedelta(days=6):
                sales7[(order.shop_id, order.product_id)] += order.quantity
        inv_rows = 0
        for shop in (us_shop, uk_shop):
            for p in products:
                cfg = COST_CFG[p.id]
                daily = sales7.get((shop.id, p.id), 0) / 7.0
                if daily < 0.15:
                    daily_calc = 0.15
                else:
                    daily_calc = daily
                default_cover = RNG.uniform(32, 52)
                on_hand = max(int(math.ceil(daily_calc * default_cover)), 8)
                reserved = max(int(on_hand * RNG.uniform(0.04, 0.10)), 1)
                safety = max(int(math.ceil(daily_calc * 8)), 10)
                in_transit = max(int(daily_calc * RNG.uniform(15, 25)), 0)
                eta = ANCHOR + timedelta(days=RNG.randint(7, 22))

                # 重点风险覆盖
                if shop.market == "US" and p.id == 1:
                    on_hand, reserved, in_transit, safety = 22, 4, 240, 60
                    eta = ANCHOR + timedelta(days=12)
                elif shop.market == "US" and p.id == 3:
                    on_hand, reserved, in_transit, safety = 20, 3, 130, 40
                    eta = ANCHOR + timedelta(days=10)
                elif shop.market == "UK" and p.id == 1:
                    on_hand, reserved, in_transit, safety = 44, 5, 90, 28
                    eta = ANCHOR + timedelta(days=15)
                elif p.id == 15 and shop.market == "US":
                    on_hand, reserved, in_transit, safety = 260, 4, 0, 25
                    eta = None
                elif p.id == 20 and shop.market == "US":
                    on_hand, reserved, in_transit, safety = 190, 3, 0, 20
                    eta = None
                elif p.id == 15 and shop.market == "UK":
                    on_hand, reserved, in_transit, safety = 110, 2, 0, 12
                    eta = None
                db.add(TkInventory(
                    shop_id=shop.id, product_id=p.id, sku=sku_for(p.id),
                    warehouse="US-EAST / NJ" if shop.market == "US" else "UK-MAN / Manchester",
                    on_hand=on_hand, reserved=reserved, in_transit=in_transit,
                    safety_stock=safety, lead_time_days=cfg[11],
                    in_transit_eta=eta, moq=cfg[12],
                ))
                inv_rows += 1
        db.flush()
        print(f"inventory rows: {inv_rows}")

        db.commit()
        print("TK mock data seeded ok")
        # 基于数据生成当日异常预警 + 历史闭环示例 + 预生成晨报（幂等）
        from app.services import ops_service
        print("alerts created:", ops_service.generate_alerts(db, ANCHOR))
        print("history alerts seeded:", ops_service.seed_history_alerts(db, ANCHOR))
        brief = ops_service.get_briefing(db, ANCHOR, refresh=True)
        print("briefing headline:", brief["headline"][:80])
    finally:
        db.close()


if __name__ == "__main__":
    main()
