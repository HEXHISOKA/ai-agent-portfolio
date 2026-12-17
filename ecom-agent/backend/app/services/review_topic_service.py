"""差评主题自动发现：LLM 对 1–2 星评价做语义聚类，比较本期与上期变化。

LLM 不可用时退回规则聚类，保证页面仍可展示（generated_by=fallback）。
"""
from __future__ import annotations

import json
import time
from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.models.ops import TkProduct, TkReview
from app.services import llm_service, ops_service

_CACHE: dict[tuple[str, int, int | None], tuple[float, dict[str, Any]]] = {}
_CACHE_TTL = 600

_PROMPT = """你是 TikTok 店铺差评分析助手。下面给出本期与上期的 1–2 星差评（含编号、日期、商品、星级、英文原文）。
请把所有差评按“问题根因 / 现象”归纳为最多 6 个中文主题：
1. 同一根因跨商品要合并（例如鞋底脱胶、胶水失效、鞋底开裂、鞋面与鞋底分离归为一个主题）。
2. 不要按商品名或单条评价拆主题；每一条差评最多归入一个主题。
3. 只输出一个 JSON 对象，不要解释、不要 Markdown 代码围栏：
{"topics":[{"label":"中文主题名","description":"一句话说明","keywords":["关键词"],"current_ids":["RV..."],"previous_ids":["RV..."],"suggested_action":"建议动作"}]}
4. current_ids 只能选本期列表中的编号，previous_ids 只能选上期列表中的编号；没有则空数组。
5. 主题按本期条数从多到少输出。"""

_FALLBACK_THEMES = [
    ("鞋底脱胶 / 开裂 / 鞋面分离",
     ("sole", "glue", "unglue", "separat", "crack", "peel", "detach", "opening up", "gaping"),
     "鞋底与鞋面胶合失效、开裂或分离", "抽检在库/在途批次，核对胶合工序并暂停相关广告放量"),
    ("尺码 / 版型不符",
     ("size", "fit", "runs large", "runs small", "chart", "narrow", "too big", "too small"),
     "尺码偏大偏小或版型与描述不一致", "核对尺码表与主图标注，补充实测尺寸"),
    ("做工 / 缝线 / 五金耐久",
     ("seam", "stitch", "zipper", "loose", "handle", "strap", "thread"),
     "缝线、拉链、手柄等做工问题", "反馈供应商加强来料与出货抽检"),
    ("功能故障（电子 / 个护）",
     ("stopped working", "battery", "charge", "bluetooth", "no sound", "flicker", "cursor", "keys", "socket", "motor"),
     "电子产品或个护小家电功能失效", "按批次抽检并核对供应商不良率"),
    ("面料缩水 / 掉色 / 材质",
     ("shrink", "fade", "color", "thin", "fabric", "material"),
     "水洗缩水、掉色或面料与描述不符", "更新洗涤说明与详情页面料参数"),
    ("包装破损 / 漏液",
     ("leak", "dented", "box", "packaging", "crushed", "scratched"),
     "运输包装破损或液体泄漏", "升级缓冲包装并复核头程装载"),
    ("气味 / 肤感刺激",
     ("smell", "odor", "fragrance", "broke me out", "greasy", "white cast", "irritat"),
     "异味、香精或肤感不适", "核查来料气味与配方/材质合规"),
]
_FALLBACK_OTHER = ("其他质量 / 体验问题", (), "未归入以上主题的零散负评", "汇总给品控人工复核")


def _parse_json_object(text: str) -> dict[str, Any]:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("模型未返回 JSON 对象")
    data = json.loads(cleaned[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("模型返回结构不正确")
    return data


def _row_dict(r: TkReview, product: TkProduct | None) -> dict[str, Any]:
    return {
        "review_no": r.review_no, "review_id": r.id,
        "created_date": r.created_date.isoformat(), "market": r.market,
        "product_id": r.product_id, "product_name": product.name if product else str(r.product_id),
        "rating": r.rating, "content": r.content, "language": r.language,
    }


def _build_result(anchor: date, days: int, rows_cur: list[dict], rows_prev: list[dict],
                  topics_raw: list[dict], generated_by: str, total_reviews_cur: int,
                  total_reviews_prev: int) -> dict[str, Any]:
    cur_map = {r["review_no"]: r for r in rows_cur}
    prev_map = {r["review_no"]: r for r in rows_prev}
    used_cur: set[str] = set()
    used_prev: set[str] = set()
    topics = []
    for t in topics_raw:
        label = str(t.get("label") or "").strip()
        if not label:
            continue
        cur_ids = [str(x) for x in (t.get("current_ids") or []) if str(x) in cur_map and str(x) not in used_cur]
        prev_ids = [str(x) for x in (t.get("previous_ids") or []) if str(x) in prev_map and str(x) not in used_prev]
        used_cur.update(cur_ids)
        used_prev.update(prev_ids)
        cur_n, prev_n = len(cur_ids), len(prev_ids)
        if cur_n == 0 and prev_n == 0:
            continue
        if prev_n == 0:
            change_pct = None
            is_new = cur_n > 0
        else:
            change_pct = round((cur_n - prev_n) / prev_n * 100, 1)
            is_new = False
        example_rows = sorted((cur_map[i] for i in cur_ids), key=lambda x: x["created_date"], reverse=True)[:3]
        product_counts: dict[str, int] = defaultdict(int)
        for rid in cur_ids:
            product_counts[cur_map[rid]["product_name"]] += 1
        if cur_n >= 8 and (prev_n == 0 or cur_n >= prev_n * 2):
            severity = "critical"
        elif cur_n >= 4 and cur_n > prev_n:
            severity = "warning"
        else:
            severity = "normal"
        topics.append({
            "label": label,
            "description": str(t.get("description") or "").strip(),
            "keywords": [str(k) for k in (t.get("keywords") or []) if str(k).strip()][:10],
            "count": cur_n, "previous_count": prev_n,
            "change_pct": change_pct, "is_new": is_new,
            "share_pct": round(cur_n / len(rows_cur) * 100, 1) if rows_cur else 0.0,
            "severity": severity,
            "products": [{"product_name": k, "count": v} for k, v in sorted(product_counts.items(), key=lambda kv: -kv[1])],
            "examples": example_rows,
            "suggested_action": str(t.get("suggested_action") or "").strip(),
        })
    # 未归入任何主题的负评归入“其他”，避免总数对不上
    rest_cur = [r["review_no"] for r in rows_cur if r["review_no"] not in used_cur]
    rest_prev = [r["review_no"] for r in rows_prev if r["review_no"] not in used_prev]
    if rest_cur or rest_prev:
        example_rows = sorted((cur_map[i] for i in rest_cur), key=lambda x: x["created_date"], reverse=True)[:3]
        topics.append({
            "label": "其他零散负评", "description": "未归入主要主题的零散反馈",
            "keywords": [], "count": len(rest_cur), "previous_count": len(rest_prev),
            "change_pct": None if not rest_prev else round((len(rest_cur) - len(rest_prev)) / len(rest_prev) * 100, 1),
            "is_new": bool(rest_cur and not rest_prev),
            "share_pct": round(len(rest_cur) / len(rows_cur) * 100, 1) if rows_cur else 0.0,
            "severity": "normal",
            "products": [], "examples": example_rows,
            "suggested_action": "人工复核零散负评，确认是否形成新主题",
        })
    topics.sort(key=lambda x: (-x["count"], -x["previous_count"], x["label"]))
    return {
        "anchor_date": anchor.isoformat(), "days": days,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "generated_by": generated_by,
        "method_note": "本期=近 %d 天，上期=再往前 %d 天；仅统计 1–2 星评价。" % (days, days),
        "total_negative_current": len(rows_cur),
        "total_negative_previous": len(rows_prev),
        "negative_rate_current_pct": round(len(rows_cur) / total_reviews_cur * 100, 1) if total_reviews_cur else 0.0,
        "negative_rate_previous_pct": round(len(rows_prev) / total_reviews_prev * 100, 1) if total_reviews_prev else 0.0,
        "total_reviews_current": total_reviews_cur,
        "total_reviews_previous": total_reviews_prev,
        "topics": topics,
    }


def _fallback_topics(rows_cur: list[dict], rows_prev: list[dict]) -> list[dict]:
    topics = []
    for label, keywords, desc, action in _FALLBACK_THEMES + [_FALLBACK_OTHER]:
        cur_ids, prev_ids = [], []
        for r in rows_cur:
            text = (r["content"] or "").lower()
            if (not keywords) and any((r["content"] or "").lower().find(k) >= 0 for k in ()):
                continue
            if keywords and any(k in text for k in keywords):
                cur_ids.append(r["review_no"])
        for r in rows_prev:
            text = (r["content"] or "").lower()
            if keywords and any(k in text for k in keywords):
                prev_ids.append(r["review_no"])
        if keywords == ():
            # 其他主题最后收集未匹配任何规则的
            pass
        if cur_ids or prev_ids:
            topics.append({"label": label, "description": desc, "keywords": list(keywords),
                           "current_ids": cur_ids, "previous_ids": prev_ids,
                           "suggested_action": action})
    # 其他：未被前面主题命中的
    matched_cur = {rid for t in topics for rid in t["current_ids"]}
    matched_prev = {rid for t in topics for rid in t["previous_ids"]}
    rest_cur = [r["review_no"] for r in rows_cur if r["review_no"] not in matched_cur]
    rest_prev = [r["review_no"] for r in rows_prev if r["review_no"] not in matched_prev]
    if rest_cur or rest_prev:
        topics = [t for t in topics if t["label"] != _FALLBACK_OTHER[0]]
        topics.append({"label": _FALLBACK_OTHER[0], "description": _FALLBACK_OTHER[2], "keywords": [],
                       "current_ids": rest_cur, "previous_ids": rest_prev,
                       "suggested_action": _FALLBACK_OTHER[3]})
    return topics


def discover_topics(db: Session, days: int = 7, shop_id: int | None = None,
                    refresh: bool = False) -> dict[str, Any]:
    days = max(1, min(int(days or 7), 30))
    anchor = ops_service.latest_biz_date(db)
    key = (anchor.isoformat(), days, shop_id)
    cached = _CACHE.get(key)
    if cached and not refresh and time.time() - cached[0] < _CACHE_TTL:
        return cached[1]

    start_cur = anchor - timedelta(days=days - 1)
    start_prev = anchor - timedelta(days=2 * days - 1)
    end_prev = anchor - timedelta(days=days)
    products = {p.id: p for p in db.query(TkProduct).all()}

    def load(start: date, end: date, neg_only: bool = False):
        q = db.query(TkReview).filter(TkReview.created_date >= start, TkReview.created_date <= end)
        if shop_id:
            q = q.filter(TkReview.shop_id == shop_id)
        if neg_only:
            q = q.filter(TkReview.rating <= 2)
        return q.order_by(TkReview.created_date.desc(), TkReview.id.desc()).all()

    cur_all = load(start_cur, anchor)
    prev_all = load(start_prev, end_prev)
    cur_neg = [_row_dict(r, products.get(r.product_id)) for r in cur_all if r.rating <= 2][:120]
    prev_neg = [_row_dict(r, products.get(r.product_id)) for r in prev_all if r.rating <= 2][:120]
    if not cur_neg and not prev_neg:
        result = _build_result(anchor, days, [], [], [], "rule", len(cur_all), len(prev_all))
        result["generated_by"] = "empty"
        _CACHE[key] = (time.time(), result)
        return result

    def fmt(rows: list[dict]) -> str:
        return "\n".join(
            f"[{r['review_no']}] {r['created_date']} | {r['product_name']} | {r['rating']}星 | {r['content']}"
            for r in rows
        )

    user_input = (
        f"【本期：{start_cur} ~ {anchor}，共 {len(cur_neg)} 条负评】\n{fmt(cur_neg)}\n\n"
        f"【上期：{start_prev} ~ {end_prev}，共 {len(prev_neg)} 条负评】\n{fmt(prev_neg)}"
    )
    try:
        text = llm_service.complete_text(_PROMPT, user_input)
        data = _parse_json_object(text)
        raw_topics = data.get("topics")
        if not isinstance(raw_topics, list):
            raise ValueError("topics 字段缺失")
        result = _build_result(anchor, days, cur_neg, prev_neg, raw_topics, "llm",
                               len(cur_all), len(prev_all))
        if not result["topics"]:
            raise ValueError("未返回有效主题")
    except Exception:
        raw = _fallback_topics(cur_neg, prev_neg)
        result = _build_result(anchor, days, cur_neg, prev_neg, raw, "fallback",
                               len(cur_all), len(prev_all))
        result["method_note"] += "（LLM 暂不可用，本结果由规则兜底生成）"
    _CACHE[key] = (time.time(), result)
    return result
