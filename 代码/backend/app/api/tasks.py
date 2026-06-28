"""任务管理与异步引擎"""
from fastapi import APIRouter, HTTPException
router = APIRouter()

tasks_db: dict[str, dict] = {}

@router.get("/tasks/{task_id}", summary="查询任务状态")
async def get_task(task_id: str):
    """查询生成任务状态与结果"""
    from app.api.generate import tasks_db as gen_tasks
    task = gen_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"code": 0, "data": task}

@router.get("/tasks", summary="任务列表")
async def list_tasks(page: int = 1, page_size: int = 20):
    return {"code": 0, "data": {"items": [], "total": 0}}
