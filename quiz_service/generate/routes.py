from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from quiz_service.core.dependencies import get_current_user
from quiz_service.generate.services import generate_text_to_audio
from utils.database.models import User

router = APIRouter(prefix="/api/generate", tags=["generate"])


@router.get("/audio")
async def generate_audio(text: str, user: User = Depends(get_current_user)):
    """Generate audio from text"""
    audio_buffer = generate_text_to_audio(text=text)

    return StreamingResponse(
        iter([audio_buffer.getvalue()]),
        media_type="audio/mpeg",
        headers={"Content-Disposition": "inline; filename=audio.mp3"},
    )
