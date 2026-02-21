from aiogram import Bot, F, Router
from aiogram.types import Message, CallbackQuery
from aiogram.utils.deep_linking import create_start_link, decode_payload

from sqlalchemy.ext.asyncio import AsyncSession

from utils.database import database as crud
from utils.services import redis_cache
from TgBot.keyboards import user_kb

import logging

profile_router = Router()
logger = logging.getLogger(__name__)

@profile_router.callback_query(F.data == "profile")
async def profile(call: CallbackQuery, session : AsyncSession, bot : Bot):

    await call.answer()
    user_id = call.from_user.id
    username = call.from_user.username

    try:
        try:
            level_name, category_name, subscription_end_date = await crud.get_profile(session, user_id)
        except :
            level_name, category_name, subscription_end_date = '❌', '❌', '❌'
        refs = await crud.get_count_referrals(session, user_id)
        link = await create_start_link(bot,str(call.from_user.id), encode=False)

        await call.message.edit_text(text=
                    f'👤 <b>Юзернейм</b>: @{username}\n🏷️ <b>ID</b>: {user_id}\n📝 <b>Выбранная категория</b>: {category_name}\n📝 <b>Выбранный уровень</b>: {level_name}\n📊 <b>Кол-во рефералов</b>: {refs}\n\nВаша реферальная ссылка для приглашения друзей: {link}',
                    reply_markup=await user_kb.start_kb())

    except Exception as ex :
        logger.error(f'Error : %s', ex)


        
