"""图片/视频适配器"""
from app.core.adapters import BaseModelAdapter

class FluxAdapter(BaseModelAdapter):
    model_type = "image"
    model_name = "flux-dev"
    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[Flux] 图片生成: {params.get('prompt','')[:30]}...",
                "image_url": "https://example.com/flux_output.png", "usage": {}}

class DallEAdapter(BaseModelAdapter):
    model_type = "image"
    model_name = "dall-e-3"
    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[DALL-E] 图片生成: {params.get('prompt','')[:30]}...",
                "image_url": "https://example.com/dalle_output.png", "usage": {}}

class RunwayAdapter(BaseModelAdapter):
    model_type = "video"
    model_name = "runway-gen3"
    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[Runway] 视频生成中...",
                "video_url": "https://example.com/runway_output.mp4", "usage": {}}

class KlingAdapter(BaseModelAdapter):
    model_type = "video"
    model_name = "kling-1.5"
    supported_languages = ["zh"]
    language_quality = {"zh": 5}
    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[可灵] 视频生成中...",
                "video_url": "https://example.com/kling_output.mp4", "usage": {}}
