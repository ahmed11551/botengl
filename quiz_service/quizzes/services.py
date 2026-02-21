from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from utils.database.models import Word, User, LearnWord
import random
from utils.services.sel_s3 import SelectelS3


async def get_random_words(
    session: AsyncSession, category_id: int, level_id: int, limit: int = 10
):
    result = await session.execute(
        select(Word)
        .filter(Word.category_id == category_id, Word.level_id == level_id)
        .order_by(func.random())
        .limit(limit)
    )
    return result.scalars().all()


async def generate_quiz(
    session: AsyncSession, category_id: int, level_id: int, selectel_s3: SelectelS3
):
    words = await get_random_words(session, category_id, level_id)

    questions = []
    for word in words:
        wrong_options_result = await session.execute(
            select(Word.translation)
            .filter(
                Word.category_id == category_id,
                Word.level_id == level_id,
                Word.id != word.id,
            )
            .order_by(func.random())
            .limit(3)
        )
        wrong_options = wrong_options_result.scalars().all()
        options = wrong_options + [word.translation]
        random.shuffle(options)

        audio_url = await selectel_s3.get_audio_url(word.word)

        questions.append(
            {
                "word_id": word.id,
                "word": word.word,
                "translation": word.translation,
                "sentence": word.sentence,
                "audio_url": audio_url,
                "options": options,
            }
        )
    return questions


async def repeat_quiz(session: AsyncSession, user_id: int, selectel_s3: SelectelS3):
    user_ = await session.execute(select(User).where(User.user_id == user_id))
    user = user_.scalar_one_or_none()
    if not user or not user.category_id or not user.level_id:
        raise Exception("No category or level set for user.")
    return await generate_quiz(session, user.category_id, user.level_id, selectel_s3)


async def save_learned_words(session: AsyncSession, user_id: int, word_ids: list):
    existing_word_ids_result = await session.execute(
        select(LearnWord.word_id).filter(
            LearnWord.user_id == user_id, LearnWord.word_id.in_(word_ids)
        )
    )
    existing_word_ids = set(existing_word_ids_result.scalars().all())

    new_words = [
        LearnWord(user_id=user_id, word_id=wid)
        for wid in word_ids
        if wid not in existing_word_ids
    ]
    session.add_all(new_words)
    await session.commit()
