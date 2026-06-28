"""AI综合创作平台 — API入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import generate, models, tasks, export, admin, callback

@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.core.router import ModelRouter
    await ModelRouter.get_instance().load_rules()
    yield

app = FastAPI(title="AI综合创作平台", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(generate.router, prefix="/api/v1", tags=["内容生成"])
app.include_router(models.router, prefix="/api/v1", tags=["模型管理"])
app.include_router(tasks.router, prefix="/api/v1", tags=["任务管理"])
app.include_router(export.router, prefix="/api/v1/export", tags=["导出"])
app.include_router(callback.router, prefix="/api/v1/callback", tags=["回调"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["管理"])

@app.get("/health")
async def health():
    return {"status": "ok"}
