"""Voice agent service.

Single Responsibility: transcription + chat streaming logic.
Dependency Inversion: depends on OpenAIClientInterface.

Note: rate limiting is handled at the HTTP layer, not here.
"""
import json
from typing import Any, AsyncGenerator, BinaryIO, Dict, List

from backend.infrastructure.openai.interfaces import OpenAIClientInterface
from backend.prompts.voice_agent import VOICE_AGENT_SYSTEM_PROMPT
from backend.services.interfaces import IVoiceAgentService


class VoiceAgentService(IVoiceAgentService):
    """Concrete voice agent service."""

    def __init__(self, openai_client: OpenAIClientInterface) -> None:
        self._openai = openai_client

    async def transcribe(
        self,
        audio_file: BinaryIO,
        filename: str,
        content_type: str,
    ) -> str:
        """Transcribe an audio file to text."""
        actual_filename = filename or "audio.webm"
        ct = content_type or ""

        if "mp4" in ct and not actual_filename.endswith(".mp4"):
            actual_filename = "audio.mp4"
        elif "wav" in ct and not actual_filename.endswith(".wav"):
            actual_filename = "audio.wav"
        elif "ogg" in ct and not actual_filename.endswith(".ogg"):
            actual_filename = "audio.ogg"
        elif "webm" in ct or "opus" in ct:
            actual_filename = "audio.webm"

        return await self._openai.transcribe_audio(
            audio_file=audio_file,
            filename=actual_filename,
            model="whisper-1",
            language="ru",
        )

    async def chat_stream(
        self, messages: List[Dict[str, str]]
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion chunks as SSE data lines."""
        full_messages: List[Dict[str, Any]] = [
            {"role": "system", "content": VOICE_AGENT_SYSTEM_PROMPT}
        ]
        full_messages.extend(messages)

        try:
            async for chunk in self._openai.chat_completion_stream(
                messages=full_messages,
                model="gpt-4o-mini-2024-07-18",
                temperature=0.4,
                max_tokens=1000,
            ):
                data = json.dumps({"content": chunk}, ensure_ascii=False)
                yield f"data: {data}\n\n"

            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            error_data = json.dumps({"error": str(e)}, ensure_ascii=False)
            yield f"data: {error_data}\n\n"
