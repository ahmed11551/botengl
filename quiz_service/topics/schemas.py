from typing import List
from datetime import datetime
from pydantic import BaseModel


class Topic(BaseModel):
    id: int
    name: str
    theory: str
    url_video: str | None

    class Config:
        from_attributes = True


class ListTopic(BaseModel):
    topics: List[Topic]


class TopicTheory(BaseModel):
    theory: str


class Ask(BaseModel):
    id: int
    test_id: int
    question: str
    options: List[str]
    correct_answer: str
    
    class Config:
        from_attributes = True


class Test(BaseModel):
    id: int
    topic_id: int
    asks: List[Ask]

    class Config:
        from_attributes = True


class UserTestCompletion(BaseModel):
    start_at: datetime
    end_at: datetime

