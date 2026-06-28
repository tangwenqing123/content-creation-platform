"""模型列表 API — 含计费标准和多语言能力"""
from fastapi import APIRouter, Query
from app.core.router import ModelRouter

router = APIRouter()

@router.get("/models", summary="可用模型列表")
async def list_models(
    model_type: str = Query(None, description="模型类型: text/image/video"),
    language: str = Query(None, description="语言代码"),
    show_pricing: bool = Query(False, description="是否展示计费信息"),
):
    """获取所有可用AI模型，含多语言能力和计费标准"""
    router = ModelRouter.get_instance()
    models = router.get_model_list(model_type, language, show_pricing)
    return {"code": 0, "data": {"models": models, "total": len(models)}}
