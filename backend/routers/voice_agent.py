"""Voice agent router -- thin controller, delegates to VoiceAgentService.

Rate limiting is enforced via Depends(check_rate_limit).
"""
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse

from backend.dependencies import get_voice_agent_service
from backend.middleware.rate_limit import check_rate_limit
from backend.schemas.voice_agent import ChatRequest
from backend.services.voice_agent_service import VoiceAgentService

router = APIRouter(prefix="/voice_agent", tags=["voice_agent"])


@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    _ip: str = Depends(check_rate_limit),
    service: VoiceAgentService = Depends(get_voice_agent_service),
):
    """Transcribe an audio file via Whisper."""
    audio_content = await file.read()
    if len(audio_content) < 1000:
        raise HTTPException(
            status_code=400,
            detail="Аудио файл слишком короткий. Попробуйте записать более длинное сообщение.",
        )

    print(
        f"Received audio file: {file.filename}, "
        f"size: {len(audio_content)} bytes, content_type: {file.content_type}"
    )

    audio_file = BytesIO(audio_content)

    try:
        text = await service.transcribe(
            audio_file=audio_file,
            filename=file.filename or "audio.webm",
            content_type=file.content_type or "",
        )
    except ValueError as e:
        print(f"Audio validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        error_msg = str(e)
        print(f"Transcription error: {error_msg}")
        if "Invalid file or format" in error_msg:
            raise HTTPException(
                status_code=400,
                detail="Формат аудио не поддерживается. Попробуйте записать ещё раз.",
            )
        raise

    return {"text": text}


@router.post("/chat")
async def chat_stream(
    chat_request: ChatRequest,
    _ip: str = Depends(check_rate_limit),
    service: VoiceAgentService = Depends(get_voice_agent_service),
):
    """SSE endpoint for streaming agent responses."""
    messages = [{"role": m.role, "content": m.content} for m in chat_request.messages]

    return StreamingResponse(
        service.chat_stream(messages),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
