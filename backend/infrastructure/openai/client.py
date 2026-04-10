"""OpenAI client implementation.

Single Responsibility: managing the AsyncOpenAI client and executing requests.
Open/Closed: new request types can be added without modifying existing code.
Liskov Substitution: can replace any OpenAIClientInterface.

Rate limiting is handled at the HTTP layer (middleware/dependency),
so this client is a pure API wrapper with no rate-limiting concerns.
"""
import asyncio
from typing import Any, AsyncGenerator, BinaryIO, Dict, List, Optional

from openai import AsyncOpenAI

from backend.infrastructure.openai.interfaces import OpenAIClientInterface


class OpenAIClient(OpenAIClientInterface):
    """Pure OpenAI client -- no rate limiting, no IP tracking."""

    def __init__(self, api_key: str, base_url: str) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._client: Optional[AsyncOpenAI] = None
        self._client_lock = asyncio.Lock()

    async def _ensure_client(self) -> AsyncOpenAI:
        if self._client is None:
            async with self._client_lock:
                if self._client is None:
                    self._client = AsyncOpenAI(
                        api_key=self._api_key, base_url=self._base_url
                    )
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None

    # ------------------------------------------------------------------
    # OpenAIClientInterface implementation
    # ------------------------------------------------------------------

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> str:
        client = await self._ensure_client()

        kwargs: Dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "messages": messages,
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        response = await client.chat.completions.create(**kwargs)
        return response.choices[0].message.content.strip()

    async def web_search(
        self,
        prompt: str,
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.1,
        search_context_size: str = "high",
    ) -> str:
        client = await self._ensure_client()

        response = await client.responses.create(
            model=model,
            temperature=temperature,
            tools=[{"type": "web_search", "search_context_size": search_context_size}],
            input=prompt,
        )
        return response.output_text.strip()

    async def vision(
        self,
        prompt: str,
        image_base64: str,
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.3,
        max_tokens: int = 1024,
        detail: str = "auto",
    ) -> str:
        client = await self._ensure_client()

        # Detect image media type
        if image_base64.startswith("/9j/"):
            media_type = "image/jpeg"
        elif image_base64.startswith("iVBORw"):
            media_type = "image/png"
        elif image_base64.startswith("R0lGOD"):
            media_type = "image/gif"
        elif image_base64.startswith("UklGR"):
            media_type = "image/webp"
        else:
            media_type = "image/jpeg"

        image_url = f"data:{media_type};base64,{image_base64}"

        response = await client.chat.completions.create(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": image_url, "detail": detail},
                        },
                    ],
                }
            ],
        )
        return response.choices[0].message.content.strip()

    async def transcribe_audio(
        self,
        audio_file: BinaryIO,
        filename: str = "audio.webm",
        model: str = "whisper-1",
        language: str = "ru",
    ) -> str:
        from io import BytesIO
        from pydub import AudioSegment

        client = await self._ensure_client()

        audio_content = audio_file.read()
        audio_file.seek(0)

        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ".webm"
        print(f"Received audio: filename={filename}, ext={ext}, size={len(audio_content)}")

        # Convert webm/ogg to mp3 for API compatibility
        if ext in [".webm", ".ogg", ".opus"]:
            try:
                print("Converting audio to mp3...")
                audio_input = BytesIO(audio_content)
                format_name = "webm" if ext == ".webm" else ext[1:]
                audio_segment = AudioSegment.from_file(audio_input, format=format_name)

                loudness = audio_segment.dBFS
                print(f"Audio loudness: {loudness} dBFS")
                if loudness < -45:
                    raise ValueError(
                        f"Аудио слишком тихое ({loudness:.1f} dBFS). "
                        "Говорите громче или ближе к микрофону."
                    )

                mp3_buffer = BytesIO()
                audio_segment.export(mp3_buffer, format="mp3", bitrate="128k")
                mp3_buffer.seek(0)
                audio_content = mp3_buffer.read()
                filename = "audio.mp3"
                ext = ".mp3"
                print(f"Converted to mp3: size={len(audio_content)}")
            except ValueError:
                raise
            except Exception as e:
                print(f"Audio conversion failed: {e}, trying original format")

        content_type_map = {
            ".webm": "audio/webm",
            ".mp4": "audio/mp4",
            ".m4a": "audio/m4a",
            ".wav": "audio/wav",
            ".mp3": "audio/mpeg",
            ".ogg": "audio/ogg",
            ".opus": "audio/opus",
        }
        content_type = content_type_map.get(ext, "audio/mpeg")

        print(
            f"Transcribing audio: filename={filename}, "
            f"content_type={content_type}, size={len(audio_content)}"
        )

        response = await client.audio.transcriptions.create(
            model=model,
            file=(filename, audio_content, content_type),
            language=language,
        )
        return response.text.strip()

    async def chat_completion_stream(
        self,
        messages: List[Dict[str, Any]],
        model: str = "gpt-4o-mini-2024-07-18",
        temperature: float = 0.3,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        client = await self._ensure_client()

        kwargs: Dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "messages": messages,
            "stream": True,
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        stream = await client.chat.completions.create(**kwargs)

        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
