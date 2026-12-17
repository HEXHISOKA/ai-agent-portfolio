"""把旧版演示数据迁移到 TikTok Shop 店铺格式并删除旧表。

迁移内容：
- products -> tk_products（商品目录：SKU、USD 参考价、状态）
- orders   -> tk_orders（旧订单按 1 CNY = 7.10 USD 折算为本店 US 店 USD 订单，保留编号/时间/状态映射）
- reviews  -> tk_reviews（保留中文原文、晒图路径、评分与时间；language=zh）
- 所有引用 products(id) 的外键重建为引用 tk_products(id)
- 删除旧表 products / orders / reviews

幂等：旧表不存在时直接提示并退出；执行前请备份 data/ecom.db。
"""
from __future__ import annotations

import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / "data" / "ecom.db"

CNY_PER_USD = Decimal("7.10")
LEGACY_SHOP_ID = 1
LEGACY_SHOP_MARKET = "US"

STATUS_MAP = {
    "completed": "COMPLETED",
    "cancelled": "CANCELLED",
    "paid": "AWAITING_SHIPMENT",
    "shipped": "IN_TRANSIT",
}


def q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def fmt_dt(value: datetime | None) -> str | None:
    return value.strftime("%Y-%m-%d %H:%M:%S.%f") if value else None


def parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(str(value))


def table_exists(c: sqlite3.Connection, name: str) -> bool:
    return c.execute(
        "select 1 from sqlite_master where type='table' and name=?", (name,)
    ).fetchone() is not None


def migrate(db_path: Path = DB_PATH) -> None:
    c = sqlite3.connect(db_path)
    c.row_factory = sqlite3.Row
    try:
        if not all(table_exists(c, t) for t in ("products", "orders", "reviews")):
            print("旧表不存在，已完成迁移或数据库不是旧结构；未做修改")
            return

        c.execute("PRAGMA foreign_keys=OFF")
        c.execute("BEGIN IMMEDIATE")

        # 1) tk_products ----------------------------------------------------
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS tk_products (
                id INTEGER NOT NULL,
                product_no VARCHAR(32) NOT NULL,
                sku VARCHAR(32) NOT NULL,
                name VARCHAR(100) NOT NULL,
                category VARCHAR(50) NOT NULL,
                description TEXT NOT NULL,
                price_usd NUMERIC(10, 2) NOT NULL,
                status VARCHAR(16) NOT NULL,
                review_status VARCHAR(20) NOT NULL,
                create_time DATETIME NOT NULL,
                update_time DATETIME NOT NULL,
                PRIMARY KEY (id),
                UNIQUE (product_no),
                UNIQUE (sku)
            )
            """
        )
        inserted_products = 0
        if c.execute("select count(*) from tk_products").fetchone()[0] == 0:
            legacy_products = c.execute(
                "select p.id, p.name, p.category, p.description, p.shelf_status, "
                "p.review_status, p.create_time, p.update_time, c.sku, c.list_price_usd "
                "from products p join tk_product_costs c on c.product_id = p.id order by p.id"
            ).fetchall()
            for row in legacy_products:
                c.execute(
                    "insert into tk_products (id, product_no, sku, name, category, description, "
                    "price_usd, status, review_status, create_time, update_time) "
                    "values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        row["id"],
                        f"TKP{row['id']:04d}",
                        row["sku"],
                        row["name"],
                        row["category"],
                        row["description"],
                        float(row["list_price_usd"]),
                        "ACTIVE" if row["shelf_status"] == "on_sale" else "INACTIVE",
                        row["review_status"],
                        row["create_time"],
                        row["update_time"],
                    ),
                )
                inserted_products += 1
        print(f"tk_products inserted: {inserted_products}")

        sku_by_product = {
            r["product_id"]: r["sku"]
            for r in c.execute("select product_id, sku from tk_product_costs").fetchall()
        }

        # 2) legacy orders -> tk_orders -------------------------------------
        c.execute("PRAGMA table_info(tk_reviews)").fetchall()
        review_cols = [r[1] for r in c.execute("PRAGMA table_info(tk_reviews)").fetchall()]
        if "img" not in review_cols:
            c.execute("ALTER TABLE tk_reviews ADD COLUMN img VARCHAR(255)")
            print("tk_reviews.img added")

        existing_order_nos = {r[0] for r in c.execute("select order_no from tk_orders")}
        order_max_id = c.execute("select coalesce(max(id), 0) from tk_orders").fetchone()[0]
        legacy_orders = c.execute("select * from orders order by id").fetchall()
        order_id_map: dict[int, int] = {}
        order_date_seq: dict[str, int] = defaultdict(int)
        next_order_id = order_max_id
        legacy_order_nos: set[str] = set()
        for old in legacy_orders:
            next_order_id += 1
            order_id_map[old["id"]] = next_order_id
            created = parse_dt(old["create_time"])
            updated = parse_dt(old["update_time"])
            status = STATUS_MAP.get(str(old["status"]).lower(), "COMPLETED")
            currency_total = q2(Decimal(str(old["amount"])) / CNY_PER_USD)
            quantity = int(old["quantity"] or 1)
            unit_price = q2(currency_total / quantity)
            subtotal = q2(unit_price * quantity)
            total_amount = subtotal
            date_key = created.strftime("%y%m%d")
            while True:
                order_date_seq[date_key] += 1
                order_no = f"TT{LEGACY_SHOP_MARKET}{date_key}{order_date_seq[date_key]:05d}"
                if order_no not in existing_order_nos and order_no not in legacy_order_nos:
                    break
            legacy_order_nos.add(order_no)
            paid = None if status == "CANCELLED" else created + timedelta(minutes=8)
            ship_by = None if paid is None else paid + timedelta(hours=24)
            shipped_at = updated if status in ("IN_TRANSIT", "COMPLETED") else None
            delivered_at = updated if status == "COMPLETED" else None
            cancelled_at = updated if status == "CANCELLED" else None
            c.execute(
                "insert into tk_orders (id, order_no, shop_id, market, product_id, sku, quantity, "
                "unit_price, subtotal, discount_amount, shipping_fee, total_amount, currency, "
                "fx_rate_to_usd, status, order_date, order_time, paid_time, ship_by_time, "
                "shipped_at, delivered_at, cancelled_at, cancel_reason, tracking_no, carrier, "
                "warehouse, buyer_handle, buyer_region, is_affiliate, affiliate_fee, "
                "create_time, update_time) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
                "?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    next_order_id, order_no, LEGACY_SHOP_ID, LEGACY_SHOP_MARKET,
                    old["product_id"], sku_by_product.get(old["product_id"], f"QY-{old['product_id']:02d}"),
                    quantity, float(unit_price), float(subtotal), 0, 0, float(total_amount),
                    "USD", 1, status, created.date().isoformat(), fmt_dt(created),
                    fmt_dt(paid), fmt_dt(ship_by), fmt_dt(shipped_at), fmt_dt(delivered_at),
                    fmt_dt(cancelled_at), "Buyer cancelled" if cancelled_at else None,
                    f"LEG{old['id']:08d}" if shipped_at else None, "USPS" if shipped_at else None,
                    "US-EAST / NJ", f"legacy_buyer_{old['id']:03d}", "CN", 0, 0,
                    old["create_time"], old["update_time"],
                ),
            )
        print(f"orders migrated: {len(legacy_orders)} -> {order_max_id + 1}..{next_order_id}")

        # 3) legacy reviews -> tk_reviews -----------------------------------
        existing_review_nos = {r[0] for r in c.execute("select review_no from tk_reviews")}
        review_max_id = c.execute("select coalesce(max(id), 0) from tk_reviews").fetchone()[0]
        legacy_reviews = c.execute("select * from reviews order by id").fetchall()
        review_date_seq: dict[str, int] = defaultdict(int)
        next_review_id = review_max_id
        legacy_review_nos: set[str] = set()
        for old in legacy_reviews:
            next_review_id += 1
            created = parse_dt(old["create_time"])
            date_key = created.strftime("%y%m%d")
            while True:
                review_date_seq[date_key] += 1
                review_no = f"RV{date_key}{review_date_seq[date_key]:05d}"
                if review_no not in existing_review_nos and review_no not in legacy_review_nos:
                    break
            legacy_review_nos.add(review_no)
            mapped_order = order_id_map.get(old["order_id"]) if old["order_id"] else None
            img = old["img"] if old["img"] else None
            c.execute(
                "insert into tk_reviews (id, review_no, shop_id, order_id, product_id, sku, "
                "rating, content, language, market, created_date, created_at, img, has_image, "
                "helpful_count, reply_status, create_time, update_time) "
                "values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    next_review_id, review_no, LEGACY_SHOP_ID, mapped_order, old["product_id"],
                    sku_by_product.get(old["product_id"], f"QY-{old['product_id']:02d}"),
                    old["rating"], old["content"], "zh", LEGACY_SHOP_MARKET,
                    created.date().isoformat(), fmt_dt(created), img, 1 if img else 0,
                    0, "none", old["create_time"], old["update_time"],
                ),
            )
        print(f"reviews migrated: {len(legacy_reviews)} -> {review_max_id + 1}..{next_review_id}")

        # 4) 重建所有引用 products(id) 的表，使外键指向 tk_products ----------
        rebuilt = []
        table_names = [r[0] for r in c.execute(
            "select name from sqlite_master where type='table' and name not like 'sqlite_%'"
        ).fetchall()]
        for name in table_names:
            row = c.execute(
                "select sql from sqlite_master where type='table' and name=?", (name,)
            ).fetchone()
            if not row or not row[0] or name in ("products", "orders", "reviews"):
                continue
            ddl = row[0]
            if "REFERENCES products" not in ddl:
                continue
            new_ddl = ddl.replace("REFERENCES products (id)", "REFERENCES tk_products (id)")
            new_ddl = new_ddl.replace("REFERENCES products(id)", "REFERENCES tk_products (id)")
            tmp = f"{name}__new"
            c.execute(f'DROP TABLE IF EXISTS "{tmp}"')
            create_tmp = re.sub(
                r"^CREATE TABLE\s+\"?" + re.escape(name) + r"\"?", f'CREATE TABLE "{tmp}"',
                new_ddl, count=1,
            )
            c.execute(create_tmp)
            c.execute(f'INSERT INTO "{tmp}" SELECT * FROM "{name}"')
            c.execute(f'DROP TABLE "{name}"')
            c.execute(f'ALTER TABLE "{tmp}" RENAME TO "{name}"')
            rebuilt.append(name)
        print("FK rebuilt:", ", ".join(rebuilt))

        # 5) 删除旧表 --------------------------------------------------------
        for old_table in ("reviews", "orders", "products"):
            c.execute(f'DROP TABLE "{old_table}"')
            print("dropped legacy table:", old_table)

        c.commit()
        c.execute("PRAGMA foreign_keys=ON")
        fk_errors = c.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise SystemExit(f"foreign_key_check failed: {fk_errors[:5]}")
        print("foreign_key_check ok")
        counts = {}
        for t in ("tk_products", "tk_orders", "tk_reviews", "tk_product_costs", "tk_after_sales",
                  "tk_inventory", "tk_ad_spend", "ops_alerts", "diagnosis_reports", "alert_notifications"):
            counts[t] = c.execute(f"select count(*) from {t}").fetchone()[0]
        print("counts:", counts)
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DB_PATH
    migrate(target)
