"""文字模型适配器 — DeepSeek / Claude / GPT"""
from app.core.adapters import BaseModelAdapter

class DeepSeekAdapter(BaseModelAdapter):
    model_type = "text"
    model_name = "deepseek-chat"
    supported_languages = ["zh", "en", "ja", "ko", "th", "vi", "ms", "ar", "es", "fr", "de"]
    language_quality = {"zh": 5, "en": 5, "ja": 4, "ko": 4, "th": 4, "vi": 4, "ms": 3}

    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[DeepSeek] 生成结果: {params.get('prompt','')[:50]}...",
                "usage": {"input_tokens": 50, "output_tokens": 100}, "language": "zh"}

class ClaudeAdapter(BaseModelAdapter):
    model_type = "text"
    model_name = "claude-3-sonnet"
    supported_languages = ["zh", "en", "ja", "ko", "es", "fr"]
    language_quality = {"zh": 5, "en": 5, "ja": 4, "ko": 4}

    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[Claude] 生成结果: {params.get('prompt','')[:50]}...",
                "usage": {"input_tokens": 60, "output_tokens": 120}, "language": "zh"}

class GPT4oAdapter(BaseModelAdapter):
    model_type = "text"
    model_name = "gpt-4o"
    supported_languages = ["zh", "en", "ja", "ko", "th", "vi", "ms", "es", "fr", "de", "ar"]
    language_quality = {lang: 5 for lang in ["zh","en","ja","ko","th","vi","ms","es","fr","de","ar"]}

    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[GPT-4o] 生成结果: {params.get('prompt','')[:50]}...",
                "usage": {"input_tokens": 40, "output_tokens": 80}, "language": "zh"}

class GeminiAdapter(BaseModelAdapter):
    model_type = "text"
    model_name = "gemini-2.0-flash"
    supported_languages = ["zh", "en", "ja", "ko", "th", "vi", "ms"]
    language_quality = {"zh": 4, "en": 5, "ja": 4, "ko": 4, "th": 3, "vi": 3}

    async def execute(self, params: dict, task_id: str) -> dict:
        return {"content": f"[Gemini] 生成结果: {params.get('prompt','')[:50]}...",
                "usage": {"input_tokens": 30, "output_tokens": 60}, "language": "zh"}
