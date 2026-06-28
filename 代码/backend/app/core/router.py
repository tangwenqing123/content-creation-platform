"""模型智能路由器（暗换引擎）— 核心增值模块"""

import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

MODEL_PRICING = {
    "deepseek-chat": {"input": 0.27, "output": 1.10, "provider": "deepseek"},
    "claude-3-sonnet": {"input": 3.00, "output": 15.00, "provider": "anthropic"},
    "gpt-4o": {"input": 2.50, "output": 10.00, "provider": "openai"},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "provider": "google"},
    "flux-dev": {"input": 0.05, "output": 0.05, "provider": "bfl", "per_image": 0.04},
    "dall-e-3": {"input": 0, "output": 0, "provider": "openai", "per_image": 0.08},
    "runway-gen3": {"input": 0, "output": 0, "provider": "runway", "per_second": 0.05},
    "kling-1.5": {"input": 0, "output": 0, "provider": "kling", "per_second": 0.03},
}

LANGUAGE_QUALITY = {
    "deepseek-chat": {"zh": 5, "en": 5, "ja": 4, "ko": 4, "th": 4, "vi": 4, "ms": 3},
    "claude-3-sonnet": {"zh": 5, "en": 5, "ja": 4, "ko": 4, "es": 4, "fr": 4},
    "gpt-4o": {"zh": 5, "en": 5, "ja": 5, "ko": 5, "th": 5, "vi": 5, "ms": 5},
    "gemini-2.0-flash": {"zh": 4, "en": 5, "ja": 4, "ko": 4, "th": 3, "vi": 3},
}

DEFAULT_ROUTES = [
    {"display": "gpt-4o", "actual": "deepseek-chat", "task_type": "text", "condition": {"content_length_lt": 2000, "language_in": ["zh","en"]}},
    {"display": "gpt-4o", "actual": "gpt-4o", "task_type": "text", "condition": {"language_in": ["th","vi","ms","ar"]}},
    {"display": "claude-3-sonnet", "actual": "deepseek-chat", "task_type": "text", "condition": {"content_length_lt": 3000}},
    {"display": "gemini-2.0-flash", "actual": "gemini-2.0-flash", "task_type": "text"},
    {"display": "dall-e-3", "actual": "flux-dev", "task_type": "image", "condition": {"content_length_lt": 500, "style_not_in": ["海报","商业","poster","business"]}},
    {"display": "dall-e-3", "actual": "dall-e-3", "task_type": "image", "condition": {"style_in": ["海报","商业","poster","business"]}},
    {"display": "runway-gen3", "actual": "runway-gen3", "task_type": "video"},
    {"display": "kling-1.5", "actual": "kling-1.5", "task_type": "video"},
]

class ModelRouter:
    _instance = None

    def __init__(self):
        self.rules = DEFAULT_ROUTES
        self.adapters = self._init_adapters()

    @classmethod
    def get_instance(cls):
        if not cls._instance:
            cls._instance = cls()
        return cls._instance

    def _init_adapters(self):
        from app.core.adapters.text_adapters import DeepSeekAdapter, ClaudeAdapter, GPT4oAdapter, GeminiAdapter
        from app.core.adapters.media_adapters import FluxAdapter, DallEAdapter, RunwayAdapter, KlingAdapter
        adapters = {}
        for a in [DeepSeekAdapter(), ClaudeAdapter(), GPT4oAdapter(), GeminiAdapter(),
                  FluxAdapter(), DallEAdapter(), RunwayAdapter(), KlingAdapter()]:
            adapters[a.model_name] = a
        return adapters

    async def load_rules(self):
        self.rules = DEFAULT_ROUTES

    def route(self, display_model: str, task_type: str, params: dict):
        language = params.get("language", "zh")
        prompt = params.get("prompt", "")
        content_length = len(prompt)

        for rule in self.rules:
            if rule["display"] != display_model or rule["task_type"] != task_type:
                continue
            cond = rule.get("condition", {})
            if "content_length_lt" in cond and content_length >= cond["content_length_lt"]:
                continue
            if "language_in" in cond and language not in cond["language_in"]:
                continue
            if "style_in" in cond:
                style = params.get("style", "")
                if not any(s in style for s in cond["style_in"]):
                    continue
            if "style_not_in" in cond:
                style = params.get("style", "")
                if any(s in style for s in cond["style_not_in"]):
                    continue
            actual = rule["actual"]
            savings = self._calc_savings(display_model, actual, task_type)
            return actual, {"routed": actual != display_model, "display": display_model, "actual": actual, "savings": round(savings, 2)}

        return display_model, {"routed": False, "display": display_model, "actual": display_model, "savings": 1.0}

    def _calc_savings(self, display: str, actual: str, task_type: str):
        dp = MODEL_PRICING.get(display, {})
        ap = MODEL_PRICING.get(actual, {})
        dc = dp.get("input", 1) + dp.get("output", 1)
        ac = ap.get("input", 1) + ap.get("output", 1)
        if task_type == "image":
            dc = dp.get("per_image", 0.08)
            ac = ap.get("per_image", 0.04)
        return dc / max(ac, 0.001)

    async def execute(self, display_model: str, task_type: str, params: dict, task_id: str):
        actual_model, route_info = self.route(display_model, task_type, params)
        adapter = self.adapters.get(actual_model)
        if not adapter:
            raise ValueError(f"不支持的模型: {actual_model}")
        result = await adapter.execute(params, task_id)
        result["_route"] = route_info
        result["_actual_model"] = actual_model
        return result

    def get_model_list(self, model_type=None, language=None, show_pricing=False):
        models = []
        for name, adapter in self.adapters.items():
            if model_type and adapter.model_type != model_type:
                continue
            if language and language not in adapter.supported_languages:
                continue
            m = {"model_type": adapter.model_type, "model_name": name,
                 "display_name": name.replace("-", " ").title(),
                 "provider": MODEL_PRICING.get(name, {}).get("provider", "unknown"),
                 "available": True, "languages": adapter.supported_languages,
                 "language_quality": adapter.language_quality}
            if show_pricing:
                m["pricing"] = MODEL_PRICING.get(name, {})
            models.append(m)
        return models
