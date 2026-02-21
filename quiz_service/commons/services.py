from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from utils.database.models import Level, Category, Word
from utils.services.sel_s3 import SelectelS3
from typing import List, Dict


# Получение всех уровней
async def get_all_levels(session: AsyncSession, selectel_s3: SelectelS3):
    result = await session.execute(select(Level))
    levels = result.scalars().all()

    for level in levels:
        level.photo_url = await selectel_s3.get_image_url(level.level_name)
        # level.photo_url = ""

    return levels


# Категории по заданному уровню:
async def get_categories_by_level(
    session: AsyncSession, level_id: int, selectel_s3: SelectelS3
):
    result = await session.execute(
        select(Category).where(Category.level_id == level_id)
    )
    categories = result.scalars().all()

    for category in categories:
        category.photo_url = await selectel_s3.get_image_url(category.name)
        # category.photo_url = ""

    return categories

async def get_level_category_words(level_id: int, category_id: int, session: AsyncSession) -> List[Dict]:
    result = await session.execute(
        select(Word).where(Word.level_id == level_id).where(Word.category_id == category_id)
    )
    words = result.scalars().all()
    return [
        {
            "id": word.id,
            "word": word.word,
            "sentence": word.sentence,
            "translation": word.translation,
            "url_audio": word.url_audio,
            "url_video": word.url_video,
            "level_id": word.level_id,
            "category_id": word.category_id
        } for word in words
    ]