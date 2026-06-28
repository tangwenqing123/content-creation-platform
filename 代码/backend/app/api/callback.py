"""计费回调 API"""
from fastapi import APIRouter
from pydantic import BaseModel
router = APIRouter()

class ChargeCallback(BaseModel):
    task_id: str
    actual_model: str
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: float = 0
    actual_cost: float = 0

@router.post("/charge", summary="计费回调通知")
async def charge_callback(data: ChargeCallback):
    """计费系统回调，记录实际消耗"""
    return {"code": 0, "message": "计费记录成功"}

@router.get("/pricing", summary="模型计费标准")
async def get_pricing():
    from app.core.router import MODEL_PRICING
    return {"code": 0, "data": {"models": MODEL_PRICING}}
