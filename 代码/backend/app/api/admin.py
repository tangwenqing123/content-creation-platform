"""管理后台 API"""
from fastapi import APIRouter
router = APIRouter()

@router.get("/routes", summary="路由规则列表")
async def list_routes():
    from app.core.router import ModelRouter
    router_engine = ModelRouter.get_instance()
    return {"code": 0, "data": {"rules": router_engine.rules, "total": len(router_engine.rules)}}

@router.get("/stats", summary="系统统计")
async def get_stats():
    return {"code": 0, "data": {"total_tasks": 0, "total_cost": 0, "total_savings": 0}}
