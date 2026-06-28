"""统一内容生成 API"""
import uuid
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.core.router import ModelRouter

router = APIRouter()
logger = logging.getLogger(__name__)
tasks_db: dict[str, dict] = {}


class GenerateRequest(BaseModel):
    model: str
    task_type: str = "text"
    prompt: str
    language: str = "zh"
    style: str = ""
    max_tokens: int = 2048
    stream: bool = False


class GenerateResponse(BaseModel):
    code: int = 0
    task_id: str = ""
    data: dict = {}
    message: str = ""


@router.post("/generate", summary="统一生成入口")
async def generate(data: GenerateRequest):
    """统一AI内容生成接口，支持智能路由（暗换）"""
    task_id = str(uuid.uuid4())
    router = ModelRouter.get_instance()

    try:
        # 智能路由+执行
        result = await router.execute(data.model, data.task_type, data.dict(), task_id)
        actual_model = result.pop("_actual_model", data.model)
        route_info = result.pop("_route", {})

        # 保存任务
        tasks_db[task_id] = {
            "id": task_id, "status": "done", "display_model": data.model,
            "actual_model": actual_model, "result": result, "route": route_info,
        }

        return GenerateResponse(task_id=task_id, data={
            "content": result.get("content", ""),
            "image_url": result.get("image_url", ""),
            "video_url": result.get("video_url", ""),
            "actual_model": actual_model,
            "routed": route_info.get("routed", False),
            "route_savings": route_info.get("savings_multiplier", 1.0),
        })

    except Exception as e:
        logger.exception("生成失败")
        tasks_db[task_id] = {"id": task_id, "status": "failed", "error": str(e)}
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/batch", summary="批量生成")
async def batch_generate(requests: list[GenerateRequest]):
    """批量内容生成"""
    results = []
    for req in requests:
        try:
            r = await generate(req)
            results.append({"task_id": r.task_id, "status": "done"})
        except Exception as e:
            results.append({"task_id": "", "status": "failed", "error": str(e)})
    return {"code": 0, "data": {"results": results}}
