from contextlib import asynccontextmanager
import logging
import threading
import time
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import logging
from app.config import UPLOAD_DIR, BASE_DIR
from app.models.user import User
from app.models.diagnosis_report import DiagnosisReport
from app.models.alert_notification import AlertNotification
from app.models import ops as ops_models  # noqa: F401 注册 TikTok 运营表到 metadata
from app.observability.models import AgentRun, AgentRunStep, AgentFeedback
from app.database import Base, engine
from app.api import api
from starlette.middleware.cors import CORSMiddleware
from app.common.exceptions import (
    BusinessException,
    business_exception_handler,
    http_excpetion_hadler,
    validation_excpetion_hadler,
    global_excpetion_hadler,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

Base.metadata.create_all(bind=engine)  # 自动帮我们创数据库表


def _warm_heavy_modules() -> None:
    """端口就绪后后台预热对话/语义重模块，避免冷启动 60 秒内无法监听端口。"""
    try:
        time.sleep(1.0)
        from app.services import chat_service, patrol_service, semantic_debug_service  # noqa: F401
        logging.getLogger(__name__).info("对话/语义重模块后台预热完成")
    except Exception:
        logging.getLogger(__name__).exception("对话/语义重模块后台预热失败")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动项目时异步预热重模块；导入失败不影响基础页面与运营接口
    threading.Thread(target=_warm_heavy_modules, name="module-warmup", daemon=True).start()
    yield


app = FastAPI(lifespan=lifespan)

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://desktop-qkgqim0.tail717559.ts.net",  # Tailscale Funnel 公网通道
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # 允许的前端源，不要直接写 ["*"]
    allow_origin_regex=r"https://([a-z0-9-]+\.)*(workbuddy\.cn|workbuddy\.link|ts\.net)",  # WorkBuddy 托管前端域名
    allow_credentials=True,  # ✅ 关键：允许前端携带 Authorization token
    allow_methods=["*"],  # 允许所有请求方法 GET POST PUT DELETE OPTIONS
    allow_headers=["*"],  # 允许所有请求头（包含Authorization）
)

app.include_router(api)

# 注册异常处理器
app.add_exception_handler(BusinessException, business_exception_handler)
app.add_exception_handler(HTTPException, http_excpetion_hadler)
app.add_exception_handler(RequestValidationError, validation_excpetion_hadler)
# 全局的异常兜底，必须放在最后注册！！
app.add_exception_handler(Exception, global_excpetion_hadler)

# 挂载静态的文件目录  http://127.0.0.1:8000/uploads/xxx.jpg
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


STATIC_DIR = BASE_DIR / "static"


@app.get("/")
def root():
    index = STATIC_DIR / "index.html"
    if index.exists():
        return FileResponse(index)
    return {"message": "FastAPI工程正在运行中"}


if (STATIC_DIR / "index.html").exists():
    _assets = STATIC_DIR / "assets"
    if _assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets)), name="assets")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        # 未命中的 /api 路由不能被 SPA 回退吞掉
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        base = STATIC_DIR.resolve()
        target = (base / full_path).resolve()
        if target.is_file() and str(target).startswith(str(base)):
            return FileResponse(target)
        return FileResponse(base / "index.html")
