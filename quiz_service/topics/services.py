from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from utils.database.models import Topic, Test, UserCompletedTest


async def get_topics_by_level(session: AsyncSession, level_id: int):
    topics = await session.execute(select(Topic).where(Topic.level_id == level_id))
    return topics.scalars().all()


async def get_topic_theory(session: AsyncSession, topic_id: int):
    topic = await session.execute(select(Topic).where(Topic.id == topic_id))
    result = topic.scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=404, detail="Topic not found")
    return result.theory


async def get_available_test(
    session: AsyncSession, topic_id: int, user_id: int
) -> Test | None:
    # Получаем все тесты темы
    tests = await session.execute(
        select(Test).where(Test.topic_id == topic_id).options(selectinload(Test.asks))
    )
    tests = tests.scalars().all()

    # Получаем пройденные тесты пользователя
    completed_tests = await session.execute(
        select(UserCompletedTest.test_id).where(UserCompletedTest.user_id == user_id)
    )
    completed_test_ids = completed_tests.scalars().all()

    # Находим первый непройденный тест
    for test in tests:
        if test.id not in completed_test_ids:
            return test

    raise HTTPException(status_code=404, detail="No available tests")


async def save_completed_test(
    session: AsyncSession, test_id: int, user_id: int
) -> Test | None:
    # Проверяем существование теста
    test = await session.execute(select(Test).where(Test.id == test_id))
    test = test.scalar_one_or_none()

    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    try:
        # создание записи о выполненном тесте
        completed_test = UserCompletedTest(user_id=user_id, test_id=test_id)
        session.add(completed_test)
        await session.commit()
        return test
    except IntegrityError:
        # если запись уже существует, просто возвращаем тест
        await session.rollback()
        return test
