from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from utils.database.models import User, LearnWord
from utils.services.sel_s3 import SelectelS3


async def get_user_info(session: AsyncSession, user_id: int, selectel_s3: SelectelS3):
    # Get user
    result = await session.execute(select(User).where(User.user_id == user_id))
    user = result.scalars().first()
    
    if not user:
        return None

    # Get learn words count
    __learn_words = await session.execute(
        select(func.count(LearnWord.id)).where(LearnWord.user_id == user.id)
    )
    learn_words = __learn_words.scalars().one()

    # Get photos if level/category exists
    level_photo = ""
    category_photo = ""
    user_photo = ""
    
    try:
        if user.level:
            level_photo = await selectel_s3.get_image_url(user.level.level_name)
        if user.category:
            category_photo = await selectel_s3.get_image_url(user.category.name)
        if user.username:
            user_photo = await selectel_s3.get_image_url(user.username)
    except Exception as e:
        # Log error but continue
        print(f"Error getting photos: {e}")

    # Безопасно получаем значения, учитывая возможность отсутствия уровня или категории
    return {
        "user_id": user.user_id,
        "username": user.username,
        # Уровень
        "level_name": user.level.level_name if user.level else None,
        "level_id": user.level_id if user.level else None,
        "level_photo": level_photo,
        # Категория
        "category_name": user.category.name if user.category else None,
        "category_id": user.category_id if user.category else None,
        "category_photo": category_photo,
        # Остальные поля
        "user_photo": user_photo,
        "words_day": user.words_time or 0,  # Если None, возвращаем 0
        "subscription_end_date": user.subscription_end_date,
        "learn_words": learn_words,
    }
