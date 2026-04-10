"""OpenAI client abstraction.

Interface Segregation: each method is a distinct capability.
Dependency Inversion: consumers depend on this ABC, not concrete client.

Rate limiting is handled at the HTTP layer (middleware), NOT here.
"""
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, BinaryIO, Dict, List, Optional


class OpenAIClientInterface(ABC):
    """Abstract OpenAI client that can be swapped for testing / other providers."""

    @abstractmethod
    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> str: ...

    @abstractmethod
    async def web_search(
        self,
        prompt: str,
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.1,
        search_context_size: str = "high",
    ) -> str: ...

    @abstractmethod
    async def vision(
        self,
        prompt: str,
        image_base64: str,
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.3,
        max_tokens: int = 1024,
        detail: str = "auto",
    ) -> str: ...

    @abstractmethod
    async def transcribe_audio(
        self,
        audio_file: BinaryIO,
        filename: str = "audio.webm",
        model: str = "whisper-1",
        language: str = "ru",
    ) -> str: ...

    @abstractmethod
    async def chat_completion_stream(
        self,
        messages: List[Dict[str, Any]],
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]: ...
