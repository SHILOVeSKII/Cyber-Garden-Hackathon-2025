"""Barcode / waste analysis service.

Single Responsibility: barcode lookup + waste analysis business logic.
Dependency Inversion: depends on OpenAIClientInterface and BarcodeParserInterface.

Note: rate limiting is handled at the HTTP layer, not here.
"""
import json
import re
from typing import Any, Dict, Optional

from backend.core.cache import AsyncCache
from backend.infrastructure.barcode_parser.interfaces import BarcodeParserInterface
from backend.infrastructure.openai.interfaces import OpenAIClientInterface
from backend.prompts.disposal_instructions import (
    DISPOSAL_SYSTEM_PROMPT,
    DISPOSAL_USER_PROMPT,
)
from backend.services.interfaces import IBarcodeService


class BarcodeService(IBarcodeService):
    """Concrete barcode service."""

    def __init__(
        self,
        openai_client: OpenAIClientInterface,
        barcode_parser: BarcodeParserInterface,
    ) -> None:
        self._openai = openai_client
        self._parser = barcode_parser
        self._llm_cache: AsyncCache = AsyncCache()
        self._waste_cache: AsyncCache = AsyncCache()
        self._disposal_cache: AsyncCache = AsyncCache()

    # ------------------------------------------------------------------
    # IBarcodeService
    # ------------------------------------------------------------------

    async def parse_barcode_web(self, barcode: int) -> Optional[str]:
        return await self._parser.parse(barcode)

    async def parse_barcode_llm(self, barcode: int) -> Optional[str]:
        cache_key = str(barcode)
        cached = self._llm_cache.get(cache_key)
        if cached is not None:
            return cached

        async def _fetch():
            try:
                text = await self._openai.web_search(
                    prompt=(
                        f"Найди название товара по штрих-коду (EAN): {barcode}. "
                        "Ответь ТОЛЬКО названием товара, без пояснений. "
                        "Если не найдено - ответь null."
                    ),
                    temperature=0.1,
                )
                if text.lower() in [
                    "null", "не найден", "не найдено", "not found", "none",
                ]:
                    return None
                return text
            except Exception:
                return None

        return await self._llm_cache.get_or_set(cache_key, _fetch)

    async def parse_waste(self, product_desc: str) -> Dict[str, Any]:
        cached = self._waste_cache.get(product_desc)
        if cached is not None:
            return cached

        async def _fetch():
            try:
                text = await self._openai.web_search(
                    prompt=(
                        f"Проанализируй товар `{product_desc}` для сортировки мусора. "
                        "Разбери на компоненты и укажи типы отходов: стекло, пластик, "
                        "металл, бумага, картон, фольга, тетрапак, органика, опасные отходы. "
                        'Ответь кратко в формате JSON: {"элемент": "тип отхода", ...}'
                    ),
                    temperature=0.1,
                )
                return self._parse_json_response(text)
            except Exception as e:
                return {"error": f"Ошибка анализа: {str(e)}"}

        return await self._waste_cache.get_or_set(product_desc, _fetch)

    async def generate_disposal_instructions(
        self, name: str, params: Dict[str, str]
    ) -> Dict[str, Any]:
        cache_key = f"{name}:{json.dumps(params, sort_keys=True, ensure_ascii=False)}"
        cached = self._disposal_cache.get(cache_key)
        if cached is not None:
            return cached

        async def _fetch():
            try:
                params_str = ", ".join(f"{k}: {v}" for k, v in params.items())
                user_msg = DISPOSAL_USER_PROMPT.format(name=name, params=params_str)

                text = await self._openai.chat_completion(
                    messages=[
                        {"role": "system", "content": DISPOSAL_SYSTEM_PROMPT},
                        {"role": "user", "content": user_msg},
                    ],
                    temperature=0.3,
                )
                return self._parse_json_response(text)
            except Exception as e:
                return {"error": f"Ошибка генерации инструкций: {str(e)}"}

        return await self._disposal_cache.get_or_set(cache_key, _fetch)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_json_response(text: str) -> Dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            json_match = re.search(
                r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text
            )
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            return {"error": "Не удалось распарсить JSON из ответа", "raw_response": text}
