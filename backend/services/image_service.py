"""Image analysis service.

Single Responsibility: image processing business logic.
Dependency Inversion: depends on OpenAIClientInterface.

Note: rate limiting is handled at the HTTP layer, not here.
"""
import hashlib
import json
import re
from typing import Any, Dict

from backend.core.cache import AsyncCache
from backend.infrastructure.openai.interfaces import OpenAIClientInterface
from backend.prompts.waste_analysis import (
    BARCODE_DETECTION_PROMPT,
    WASTE_ANALYSIS_PROMPT,
)
from backend.services.interfaces import IImageService


class ImageService(IImageService):
    """Concrete image analysis service."""

    def __init__(self, openai_client: OpenAIClientInterface) -> None:
        self._openai = openai_client
        self._cache: AsyncCache = AsyncCache()

    # ------------------------------------------------------------------
    # IImageService
    # ------------------------------------------------------------------

    async def analyze_waste(self, image_base64: str) -> Dict[str, Any]:
        return await self._process_image_json(
            prompt=WASTE_ANALYSIS_PROMPT,
            image_base64=image_base64,
            detail="high",
            max_tokens=1536,
            temperature=0.0,
        )

    async def detect_barcode(self, image_base64: str) -> Dict[str, Any]:
        result = await self._process_image(
            prompt=BARCODE_DETECTION_PROMPT,
            image_base64=image_base64,
            detail="high",
            max_tokens=64,
            temperature=0.0,
        )

        if not result["success"]:
            return result

        content = result["content"].strip()

        if content == "NOT_FOUND" or not content:
            return {"success": False, "error": "Штрихкод не найден на изображении"}

        digits = re.sub(r"\D", "", content)
        if not digits:
            return {
                "success": False,
                "error": "Не удалось распознать цифры штрихкода",
                "raw_content": content,
            }

        return {"success": True, "barcode": digits}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _cache_key(self, prompt: str, image_base64: str) -> str:
        image_hash = hashlib.md5(image_base64.encode()).hexdigest()
        return f"{prompt[:50]}:{image_hash}"

    async def _process_image(
        self,
        prompt: str,
        image_base64: str,
        detail: str = "high",
        max_tokens: int = 1024,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        key = self._cache_key(prompt, image_base64)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        try:
            content = await self._openai.vision(
                prompt=prompt,
                image_base64=image_base64,
                temperature=temperature,
                max_tokens=max_tokens,
                detail=detail,
            )
            result: Dict[str, Any] = {"success": True, "content": content}
        except Exception as e:
            result = {"success": False, "error": f"Ошибка обработки изображения: {e}"}

        self._cache.set(key, result)
        return result

    async def _process_image_json(
        self,
        prompt: str,
        image_base64: str,
        detail: str = "auto",
        max_tokens: int = 1024,
        temperature: float = 0.3,
    ) -> Dict[str, Any]:
        result = await self._process_image(
            prompt=prompt,
            image_base64=image_base64,
            detail=detail,
            max_tokens=max_tokens,
            temperature=temperature,
        )

        if not result["success"]:
            return result

        content = result["content"]

        try:
            data = json.loads(content)
            return {"success": True, "data": data}
        except json.JSONDecodeError:
            pass

        # Try extracting JSON from markdown block
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
        if json_match:
            try:
                data = json.loads(json_match.group(1).strip())
                return {"success": True, "data": data}
            except json.JSONDecodeError:
                pass

        # Try finding a JSON object in text
        json_match = re.search(r"\{[\s\S]*\}", content)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return {"success": True, "data": data}
            except json.JSONDecodeError:
                pass

        return {
            "success": False,
            "error": "Не удалось распарсить JSON из ответа",
            "raw_content": content,
        }
