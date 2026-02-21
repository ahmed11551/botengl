from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from ..types.user_types import TelegramUserId


class UserInfo(BaseModel):
    user_id: TelegramUserId
    username: Optional[str]
    level_name: Optional[str]
    category_name: Optional[str]
    level_id: Optional[int]
    category_id: Optional[int]
    level_photo: str
    category_photo: str
    user_photo: str
    words_day: int
    subscription_end_date: Optional[datetime]
    learn_words: int

    class Config:
        from_attributes = True  # новое название для orm_mode в Pydantic v2
