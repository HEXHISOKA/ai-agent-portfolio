# -*- coding: utf-8 -*-
"""按当前 .env 的 EMBEDDING_* 配置重建 Chroma 语义索引（商品 20 + 评价 401 = 421 条文档）。

在 backend 目录下执行：  python -m scripts.rebuild_vector_index
未配置 EMBEDDING_BASE_URL / EMBEDDING_API_KEY / EMBEDDING_MODEL 时无法构建。
买家晒图描述为可选视觉能力；VISION_* 未配置时只保留文字索引。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> None:
    try:
        from app.services.semantic_service import rebuild_index
        count = rebuild_index()
    except Exception as exc:  # noqa: BLE001 - 给本地使用者可读的失败原因
        raise SystemExit(f"重建语义索引失败：{exc}")
    print(f"语义索引重建完成：{count} 条文档（集合 ecom_texts）")


if __name__ == "__main__":
    main()
