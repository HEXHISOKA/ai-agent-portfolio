"""数据源路由与来源契约：本店业务库（已接入）与 EchoTik 市场数据（未接入，预留适配器）。

数据源是工具层属性，不是产品入口：同一会话内按问题语义自动识别本店/市场/对比意图，
所有工具结果带 source/scope 元数据；当前仅本店业务库可用，市场意图给出明确未接入提示。
"""
import re
from typing import Any

STORE_SOURCE = {"code": "store", "label": "本店业务库", "kind": "store"}
MARKET_SOURCE = {"code": "market:echotik", "label": "市场数据（EchoTik，未接入）", "kind": "market"}

# 市场数据适配器预留开关：接入 EchoTik API 后置为 True 并在 market_query 补实现。
MARKET_AVAILABLE = False
MARKET_PROVIDER = "EchoTik"

_STORE_HINT = re.compile(r"本店|我们店|咱们店|自家|店内|店里|本店铺|本商家|自己店")
_MARKET_HINT = re.compile(
    r"行业|市场(?!价)|大盘|全网|全行业|平台(?:上|的)?(?:数据|行情)|竞品|同行|"
    r"其他店铺|别的店铺|别家店|EchoTik|echotik|TikTok|tiktok|抖音|"
    r"大盘数据|类目大盘|行业平均|市场数据|市场行情",
    re.IGNORECASE,
)
_COMPARE_HINT = re.compile(
    r"对比|相比|比较|相较|差距|高于|低于|比行业|和行业|跟行业|比同行|和同行|"
    r"比市场|和市场|跟市场|与市场|与行业|同行业"
)


class MarketSourceUnavailable(ValueError):
    """市场数据源尚未接入时的统一异常。"""


def classify_source_intent(question: str) -> dict[str, Any]:
    """按问题语义判断需要本店数据、市场数据还是两者对比。

    问句只出现"对比/比较"而没有市场类词时仍视为本店内部对比，避免误判为跨源对比。
    """
    text = (question or "").strip()
    has_store = bool(_STORE_HINT.search(text))
    has_market = bool(_MARKET_HINT.search(text))
    has_compare = bool(_COMPARE_HINT.search(text))
    if has_market:
        intent = "compare" if (has_compare or has_store) else "market"
    else:
        intent = "store"
    return {
        "intent": intent,
        "store_mentioned": has_store,
        "market_mentioned": has_market,
        "compare_mentioned": has_compare,
        "market_available": MARKET_AVAILABLE,
        "market_provider": MARKET_PROVIDER,
        "sources": [STORE_SOURCE, MARKET_SOURCE],
    }


def unavailable_message(intent: str = "market") -> str:
    """当前市场数据未接入时给用户的可读说明。"""
    if intent == "compare":
        return (
            "当前仅接入本店业务库，EchoTik 市场数据源尚未接入，暂时无法做本店与市场/行业的对比。"
            "如需查询本店数据，可以直接提问（例如本店某品类或商品的评价占比）。"
        )
    return (
        "当前仅接入本店业务库，EchoTik 等市场数据源尚未接入，无法查询全行业或平台市场数据。"
        "如需判断本店情况，可以直接提问本店的商品、订单或评价数据。"
    )


def market_query(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """EchoTik 市场数据适配器预留入口；接入 API 前统一拒绝，不伪造市场数据。"""
    raise MarketSourceUnavailable(unavailable_message("market"))
