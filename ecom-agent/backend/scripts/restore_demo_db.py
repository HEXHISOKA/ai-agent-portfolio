# -*- coding: utf-8 -*-
"""把 sql/ecom-analysis-agent.sql 演示快照还原为 backend/data/ecom.db（SQLite）。

在 backend 目录下执行：

    python -m scripts.restore_demo_db            # 目标不存在时才写入
    python -m scripts.restore_demo_db --force    # 覆盖现有 data/ecom.db
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
SQL_PATH = BACKEND.parent / "sql" / "ecom-analysis-agent.sql"
DB_PATH = BACKEND / "data" / "ecom.db"


def main() -> None:
    parser = argparse.ArgumentParser(description="还原 SQLite 演示数据库")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的 data/ecom.db")
    parser.add_argument("--db", type=Path, default=DB_PATH, help="目标 SQLite 文件路径")
    args = parser.parse_args()

    if not SQL_PATH.exists():
        raise SystemExit(f"找不到快照文件：{SQL_PATH}")
    if args.db.exists() and not args.force:
        raise SystemExit(f"{args.db} 已存在；确认覆盖请加 --force（会清空当前本地数据）")

    args.db.parent.mkdir(parents=True, exist_ok=True)
    if args.force:
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(args.db) + suffix)
            if p.exists():
                p.unlink()

    conn = sqlite3.connect(args.db)
    try:
        conn.executescript(SQL_PATH.read_text(encoding="utf-8"))
        conn.commit()
        integrity = conn.execute("PRAGMA foreign_key_check").fetchall()
        if integrity:
            raise SystemExit(f"外键检查失败：{integrity[:3]}")
        for table in ("tk_products", "tk_orders", "tk_reviews", "ops_alerts"):
            count = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            print(f"  {table}: {count} 行")
    finally:
        conn.close()
    print(f"已还原演示库：{args.db}")
    print("下一步：在页面注册一个新账号登录（快照不包含任何密码哈希）；角色默认 user。")


if __name__ == "__main__":
    main()
