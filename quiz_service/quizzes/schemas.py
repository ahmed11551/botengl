from pydantic import BaseModel
from typing import List
from ..types.user_types import TelegramUserId


class QuizRequest(BaseModel):
    user_id: TelegramUserId
    level_id: int
    category_id: int


class RepeatQuizRequest(BaseModel):
    user_id: TelegramUserId


class AnswerRequest(BaseModel):
    user_id: TelegramUserId
    word_ids: List[int]


class Question(BaseModel):
    word_id: int
    word: str
    translation: str
    sentence: str
    audio_url: str
    options: List[str]


class QuizResponse(BaseModel):
    questions: List[Question]
