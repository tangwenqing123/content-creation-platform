"""AI内容创作平台 — 完整测试"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)

class TestSmoke:
    def test_health(self):
        resp = client.get("/health")
        assert resp.status_code == 200

class TestGenerate:
    def test_text_generation(self):
        resp = client.post("/api/v1/generate", json={
            "model": "gpt-4o", "task_type": "text", "prompt": "写一篇关于AI的文章",
            "language": "zh",
        })
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert "content" in data
        assert "actual_model" in data

    def test_image_generation(self):
        resp = client.post("/api/v1/generate", json={
            "model": "dall-e-3", "task_type": "image", "prompt": "一只猫",
        })
        assert resp.status_code == 200
        assert "image_url" in resp.json()["data"]

    def test_video_generation(self):
        resp = client.post("/api/v1/generate", json={
            "model": "runway-gen3", "task_type": "video", "prompt": "风景视频",
        })
        assert resp.status_code == 200

    def test_batch_generate(self):
        resp = client.post("/api/v1/generate/batch", json=[
            {"model": "gpt-4o", "prompt": "文章1", "language": "zh"},
            {"model": "gpt-4o", "prompt": "文章2", "language": "en"},
        ])
        assert resp.status_code == 200
        assert len(resp.json()["data"]["results"]) == 2

class TestModels:
    def test_list_all(self):
        resp = client.get("/api/v1/models")
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] >= 8

    def test_filter_by_type(self):
        resp = client.get("/api/v1/models?model_type=text")
        for m in resp.json()["data"]["models"]:
            assert m["model_type"] == "text"

    def test_filter_by_language(self):
        resp = client.get("/api/v1/models?language=th")
        for m in resp.json()["data"]["models"]:
            assert "th" in m["languages"]

    def test_with_pricing(self):
        resp = client.get("/api/v1/models?show_pricing=true")
        for m in resp.json()["data"]["models"]:
            assert "pricing" in m

class TestRouter:
    def test_route_deepseek(self):
        from app.core.router import ModelRouter
        router = ModelRouter.get_instance()
        actual, info = router.route("gpt-4o", "text", {"prompt": "你好", "language": "zh"})
        assert actual == "deepseek-chat"
        assert info["routed"] == True

    def test_route_thai(self):
        from app.core.router import ModelRouter
        router = ModelRouter.get_instance()
        actual, info = router.route("gpt-4o", "text", {"prompt": "สวัสดี", "language": "th"})
        assert actual == "gpt-4o"

    def test_route_image_flux(self):
        from app.core.router import ModelRouter
        router = ModelRouter.get_instance()
        actual, info = router.route("dall-e-3", "image", {"prompt": "一只猫", "language": "zh", "style": ""})
        assert actual == "flux-dev"

    def test_route_image_poster(self):
        from app.core.router import ModelRouter
        router = ModelRouter.get_instance()
        actual, info = router.route("dall-e-3", "image", {"prompt": "促销海报", "language": "zh", "style": "海报"})
        assert actual == "dall-e-3"  # 海报风格走高质量模型

class TestExport:
    def test_formats(self):
        resp = client.get("/api/v1/export/formats")
        assert resp.status_code == 200
        assert "docx" in resp.json()["data"]["formats"]

    def test_export_docx(self):
        resp = client.post("/api/v1/export/generate", json={
            "task_id": "t1", "format": "docx", "content": "测试内容", "title": "测试文档",
        })
        assert resp.status_code == 200
        assert resp.json()["data"]["file_name"].endswith(".docx")

class TestPricing:
    def test_pricing(self):
        resp = client.get("/api/v1/callback/pricing")
        assert resp.status_code == 200
        assert "deepseek-chat" in resp.json()["data"]["models"]

class TestAdmin:
    def test_routes(self):
        resp = client.get("/api/v1/admin/routes")
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] >= 8
