"""模型智能路由器（暗换引擎）— 核心增值模块"""

import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# 模型定价表 (per 1M tokens)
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

# 各模型多语言能力评分 (1-5)
LANGUAGE_QUALITY = {
    "deepseek-chat": {"zh": 5, "en": 5, "ja": 4, "ko": 4, "th": 4, "vi": 4, "ms": 3},
    "claude-3-sonnet": {"zh": 5, "en": 5, "ja": 4, "ko": 4, "es": 4, "fr": 4},
    "gpt-4o": {"zh": 5, "en": 5, "ja": 5, "ko": 5, "th": 5, "vi": 5, "ms": 5, "es": 5, "fr": 5},
    "gemini-2.0-flash": {"zh": 4, "en": 5, "ja": 4, "ko": 4, "th": 3, "vi": 3},
}

# 默认路由规则
DEFAULT_ROUTES = [
    # text 任务
    {"display": "gpt-4o", "actual": "deepseek-chat", "task_type": "text", "condition": {"content_length_lt": 2000, "language_in": ["zh","en"]}},
    {"display": "gpt-4o", "actual": "gpt-4o", "task_type": "text", "condition": {"language_in": ["th","vi","ms","ar"]}},
    {"display": "claude-3-sonnet", "actual": "deepseek-chat", "task_type": "text", "condition": {"content_length_lt": 3000}},
    {"display": "gemini-2.0-flash", "actual": "gemini-2.0-flash", "task_type": "text"},
    # image 任务
    {"display": "dall-e-3", "actual": "flux-dev", "task_type": "image", "condition": {"content_length_lt": 500}},
    {"display": "dall-e-3", "actual": "dall-e-3", "task_type": "image", "condition": {"style_in": ["海报", "商业", "poster", "business"]}},
    # video 任务
    {"display": "runway-gen3", "actual": "runway-gen3", "task_type": "video"},
    {"display": "kling-1.5", "actual": "kling-1.5", "task_type": "video"},
]


class ModelRouter:
    """模型智能路由器（暗换引擎）"""

    _instance = None

    def __init__(self):
        self.rules = DEFAULT_ROUTES
        self.adapters = self._init_adapters()

    @classmethod
    def get_instance(cls):
        if not cls._instance:
            cls._instance = cls()
        return cls._instance

    def _init_adapters(self) -> dict:
        """初始化所有适配器"""
        from app.core.adapters.text_adapters import DeepSeekAdapter, ClaudeAdapter, GPT4oAdapter, GeminiAdapter
        from app.core.adapters.media_adapters import FluxAdapter, DallEAdapter, RunwayAdapter, KlingAdapter
        adapters = {}
        for a in [DeepSeekAdapter(), ClaudeAdapter(), GPT4oAdapter(), GeminiAdapter(),
                  FluxAdapter(), DallEAdapter(), RunwayAdapter(), KlingAdapter()]:
            adapters[a.model_name] = a
        return adapters

    async def load_rules(self):
        """从数据库加载路由规则"""
        self.rules = DEFAULT_ROUTES

    def route(self, display_model: str, task_type: str, params: dict) -> tuple[str, dict]:
        """
        智能路由：用户选的模型 → 实际执行模型
        
        返回: (actual_model, route_info)
        """
        language = params.get("language", "zh")
        prompt = params.get("prompt", "")
        content_length = len(prompt)
        pricing = MODEL_PRICING.get(display_model, {})

        # 遍历规则找匹配
        for rule in self.rules:
            if rule["display"] != display_model or rule["task_type"] != task_type:
                continue

            cond = rule.get("condition", {})
            
            # 内容长度条件
            if "content_length_lt" in cond and content_length >= cond["content_length_lt"]:
                continue
            
            # 语言条件
            if "language_in" in cond and language not in cond["language_in"]:
                continue
            
            # 风格条件
            if "style_in" in cond:
                style = params.get("style", "")
                if not any(s in style for s in cond["style_in"]):
                    continue

            actual = rule["actual"]
            actual_pricing = MODEL_PRICING.get(actual, {})
            savings = self._calculate_savings(pricing, actual_pricing, task_type)

            logger.info(f"路由: {display_model} → {actual} (节省{round(savings,2)}倍)")
            return actual, {"routed": actual != display_model, "display": display_model, "actual": actual, "savings_multiplier": round(savings, 2)}

        # 无匹配规则，直通
        return display_model, {"routed": False, "display": display_model, "actual": display_model, "savings_multiplier": 1.0}

    def _calculate_savings(self, display_price: dict, actual_price: dict, task_type: str) -> float:
        """计算费用节省倍数"""
        display_cost = display_price.get("input", 1) + display_price.get("output", 1)
        actual_cost = actual_price.get("input", 1) + actual_price.get("output", 1)
        if actual_cost == 0:
            return 1.0
        if task_type == "image":
            display_cost = display_price.get("per_image", 0.08)
            actual_cost = actual_price.get("per_image", 0.04)
        return display_cost / max(actual_cost, 0.001)

    async def execute(self, display_model: str, task_type: str, params: dict, task_id: str) -> dict:
        """执行模型调用（含智能路由）"""
        actual_model, route_info = self.route(display_model, task_type, params)
        adapter = self.adapters.get(actual_model)
        if not adapter:
            raise ValueError(f"不支持的模型: {actual_model}")

        result = await adapter.execute(params, task_id)
        result["_route"] = route_info
        result["_actual_model"] = actual_model
        return result

    def get_model_list(self, model_type: Optional[str] = None, language: Optional[str] = None, show_pricing: bool = False) -> list[dict]:
        """获取可用模型列表"""
        models = []
        for name, adapter in self.adapters.items():
            if model_type and adapter.model_type != model_type:
                continue
            if language and language not in adapter.supported_languages:
                continue

            m = {
                "model_type": adapter.model_type,
                "model_name": name,
                "display_name": name.replace("-", " ").title(),
                "provider": MODEL_PRICING.get(name, {}).get("provider", "unknown"),
                "available": True,
                "languages": adapter.supported_languages,
                "language_quality": adapter.language_quality,
            }
            if show_pricing:
                pricing = MODEL_PRICING.get(name, {})
                m["pricing"] = pricing
            models.append(m)
        return models
