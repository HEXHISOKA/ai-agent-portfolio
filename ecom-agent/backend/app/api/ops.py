from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services import ops_service

router = APIRouter(prefix="/ops", tags=["TikTok 店铺运营"])
CurrentUser = Annotated[User, Depends(get_current_user)]
Db = Annotated[Session, Depends(get_db)]


class AlertTransitionRequest(BaseModel):
    action: str = Field(pattern="^(acknowledge|assign|start|resolve|reopen)$")
    note: str | None = Field(default=None, max_length=500)
    assignee: str | None = Field(default=None, max_length=64)


class PriceCheckRequest(BaseModel):
    product_id: int = Field(gt=0)
    price_usd: float = Field(gt=0, le=100000)


class FeishuPushRequest(BaseModel):
    target_type: str = Field(default="briefing", pattern="^(briefing|alert)$")
    target_id: str | None = None
    briefing_date: str | None = None
    alert_id: int | None = None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError as exc:
        raise BusinessException("日期格式应为 YYYY-MM-DD", code=400) from exc


@router.get("/integrations")
def integrations(_user: CurrentUser):
    return Response.success(data={
        "items": ops_service.get_integrations(),
        "notice": "当前仅本店拟真数据集可用于运营分析；外部平台 API 均未接入。",
    })


@router.get("/shops")
def shops(_user: CurrentUser, db: Db):
    return Response.success(data=ops_service.get_shops(db))


@router.get("/briefing")
def briefing(_user: CurrentUser, db: Db, date: str | None = None,
             refresh: bool = False):
    return Response.success(data=ops_service.get_briefing(db, _parse_date(date), refresh))


@router.post("/briefing/generate")
def generate_briefing(_user: CurrentUser, db: Db, date: str | None = None):
    data = ops_service.get_briefing(db, _parse_date(date), True)
    return Response.success(data=data, message="晨报已重新生成")


@router.get("/alerts")
def list_alerts(_user: CurrentUser, db: Db, status: str | None = None,
                severity: str | None = None, shop_id: int | None = None,
                alert_type: str | None = None):
    return Response.success(data={
        "list": ops_service.list_alerts(db, status, severity, shop_id, alert_type),
        "summary": ops_service.alert_summary(db),
    })


@router.get("/alerts/summary")
def alerts_summary(_user: CurrentUser, db: Db):
    return Response.success(data=ops_service.alert_summary(db))


@router.post("/alerts/generate")
def run_generate_alerts(_user: CurrentUser, db: Db, date: str | None = None):
    anchor = _parse_date(date) or ops_service.latest_biz_date(db)
    created = ops_service.generate_alerts(db, anchor)
    return Response.success(data={"created": created, "alert_date": anchor.isoformat()},
                            message=f"已生成 {created} 条新预警")


@router.get("/alerts/{alert_id}")
def alert_detail(alert_id: int, _user: CurrentUser, db: Db):
    return Response.success(data=ops_service.alert_detail(db, alert_id))


@router.post("/alerts/{alert_id}/transition")
def alert_transition(alert_id: int, body: AlertTransitionRequest,
                     user: CurrentUser, db: Db):
    actor = user.name or user.username
    data = ops_service.transition_alert(db, alert_id, body.action, actor, body.note, body.assignee)
    return Response.success(data=data, message="预警状态已更新")


@router.get("/after-sales")
def after_sales(_user: CurrentUser, db: Db, days: int = Query(default=7, ge=1, le=90),
                shop_id: int | None = None):
    return Response.success(data=ops_service.after_sales_analysis(db, days, shop_id))


@router.get("/review-topics")
def review_topics(_user: CurrentUser, db: Db, days: int = Query(default=7, ge=1, le=30),
                  shop_id: int | None = None, refresh: bool = False):
    # 延迟导入 LLM 依赖，缩短冷启动时间
    from app.services import review_topic_service
    return Response.success(data=review_topic_service.discover_topics(db, days, shop_id, refresh))


@router.get("/profit")
def profit(_user: CurrentUser, db: Db, days: int = Query(default=30, ge=1, le=90),
           shop_id: int | None = None):
    return Response.success(data=ops_service.profit_analysis(db, days, shop_id))


@router.post("/profit/price-check")
def profit_price_check(body: PriceCheckRequest, _user: CurrentUser, db: Db):
    return Response.success(data=ops_service.price_check(db, body.product_id, body.price_usd))


@router.get("/fulfillment")
def fulfillment(_user: CurrentUser, db: Db, days: int = Query(default=7, ge=1, le=90),
                shop_id: int | None = None):
    return Response.success(data=ops_service.fulfillment_overview(db, days, shop_id))


@router.post("/push/feishu")
def push_feishu(body: FeishuPushRequest, _user: CurrentUser, db: Db):
    data = ops_service.push_feishu(
        db, target_type=body.target_type, target_id=body.target_id,
        report_date=_parse_date(body.briefing_date), alert_id=body.alert_id,
    )
    return Response.success(data=data, message="飞书授权未接入，未发送任何消息")
