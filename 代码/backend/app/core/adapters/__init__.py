"""BaseModelAdapter — 统一适配器接口"""
from abc import ABC, abstractmethod
from typing import Any, Optional

class BaseModelAdapter(ABC):
    """所有AI模型适配器的统一接口"""

    @property
    @abstractmethod
    def model_type(self) -> str:
        """模型类型：text / image / video"""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """模型标识名"""
        ...

    @property
    def supported_languages(self) -> list[str]:
        return ["zh", "en"]

    @property
    def language_quality(self) -> dict[str, int]:
        return {"zh": 5, "en": 5}

    @abstractmethod
    async def execute(self, params: dict, task_id: str) -> dict:
        """执行模型调用"""
        ...

    async def translate_prompt(self, prompt: str, target_lang: str) -> str:
        """提示词翻译"""
        return prompt
