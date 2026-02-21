import io

from fastapi import HTTPException, status
from gtts import gTTS


def generate_text_to_audio(text: str, lang: str = "en") -> io.BytesIO:
    """
    Генерирует аудиофайл из текста
    """
    try:
        buffer = io.BytesIO()
        tts = gTTS(text=text, lang=lang)
        tts.write_to_fp(buffer)
        buffer.seek(0)
        return buffer

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Audio generation failed",
        )
