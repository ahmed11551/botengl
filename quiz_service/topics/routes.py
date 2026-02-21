from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from utils.database.engine import get_session
from utils.database.models import User
from .schemas import Topic, ListTopic, TopicTheory, Test, UserTestCompletion
from .services import (
    get_topics_by_level,
    get_topic_theory,
    get_available_test,
    save_completed_test,
)
from ..core.dependencies import get_current_user

router = APIRouter(prefix="/api/topics", tags=["topics"])


@router.get("/{level_id}", response_model=ListTopic)
async def get_topics(
    level_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    topics = await get_topics_by_level(session=session, level_id=level_id)
    return ListTopic(topics=[Topic.model_validate(topic) for topic in topics])


@router.get("/{topic_id}/theory", response_model=TopicTheory)
async def get_theory(
    topic_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    theory = await get_topic_theory(session=session, topic_id=topic_id)
    return TopicTheory(theory=theory)


@router.get("/{topic_id}/test", response_model=Test)
async def get_test(
    topic_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    test = await get_available_test(session=session, topic_id=topic_id, user_id=user.id)
    return Test.model_validate(test)


@router.post("/tests/{test_id}/completed")
async def completed_test(
    test_id: int,
    date: UserTestCompletion,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await save_completed_test(session=session, test_id=test_id, user_id=user.id)
    return {"status": "success"}
