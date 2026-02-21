from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram import Router, F, Bot
from aiogram.filters import BaseFilter, StateFilter
from aiogram.fsm.context import FSMContext

from sqlalchemy.ext.asyncio import AsyncSession

import os

from TgBot.keyboards import admin_kb
from TgBot.states import adm_state
from utils.database import admin_database

from utils import audio_worker, video_worker, redis_cache
# from tasks import send_words
from settings import settings, h
class IsAdmin(BaseFilter):

    async def __call__(self, message: Message) -> bool:
        admins = settings.ADMINS
        ad = []
        for i in admins:
            a=str(i)
            na = h(a)
            ad.append(na)
        return message.from_user.id in ad
    

admin_router = Router()

admin_router.message.filter(IsAdmin())
admin_router.callback_query.filter(IsAdmin())


@admin_router.message(F.text == '/admin')
async def admin_menu(message: Message, session : AsyncSession):
    await message.answer(text=f'Меню\n\n🔎 Получить инфо о юзере: /getuser'
                            f'\n💳 Выдать подписку: /setsub'
                            f'\n📊 Получить логи: /logs'
                            f'\n📝 Сделать рассылку: /rassilka'
                            f'\n\n<a href="https://telegra.ph/Upravlenie-adminkoj-Words-Bot-10-14">Как пользоваться админкой?</a>', reply_markup=await admin_kb.start_admin_kb())


@admin_router.message(F.text.startswith('/getuser'))
async def get_info(message: Message, session : AsyncSession):
    try:
        text = message.text.split(' ')

        user = await admin_database.get_user(session, int(text[1]))
        if user is None:
            await message.answer(text='Такого юзера нет')
            return
        else:
            user_id, userid, username, subscription_end_date, level_id, category_id = user
            await message.answer(text=f'<b>Username</b>: @{username}\n<b>ID</b>: {user_id}\n<b>Subscription end date</b>: {subscription_end_date}\n<b>Level</b>: {level_id}\n<b>Category</b>: {category_id}')
    except Exception as ex:
        print(f'Error {ex}')

@admin_router.message(F.text.startswith('/setsub'))
async def set_sub(message: Message, session : AsyncSession):
    try:
        text = message.text.split(' ')
        user_id = int(text[1])
        month = int(text[2])
        await admin_database.set_subscription(session, month, user_id)
        await message.answer(text='💰Подписка выдана')
    except Exception as ex:
        await message.answer(text=f'Error {ex}')


@admin_router.message(F.text == '/logs')
async def get_logs(message: Message, session : AsyncSession):

    try:
        phile = FSInputFile('logs/bot.log', 'bot.log')
        await message.answer_document(document=phile)
        with open('logs/bot.log', 'w') as f:
            f.write('')
    except Exception as ex:
        await message.answer(text=f'Error {ex}')

    try:
        phile_2 = FSInputFile('logs/tasks.log', 'tasks.log')
        await message.answer_document(document=phile_2)
        with open('logs/tasks.log', 'w') as f:
            f.write('')
    except Exception as ex:
        await message.answer(text=f'Error {ex}')



@admin_router.callback_query(F.data.startswith('admin_'))
async def admin_buttons(call: CallbackQuery, session : AsyncSession):
    try:
        data = call.data.split('_')
        match data[1]:
            case 'users':
                last_users = await redis_cache.get('users_count_last')
                if last_users is None:
                    last_users = await admin_database.get_users_count_last(session)
                    # print(f'Ласт юзеры из базы: {last_users}')
                    await redis_cache.set('users_count_last', last_users, 60)

                day, week, month = last_users['day'], last_users['week'], last_users['month']

                users = await redis_cache.get('users_count_all')
                if users is None:
                    users = await admin_database.get_users_count_all(session)
                    # print(f' юзеры из базы: {users}')
                    await redis_cache.set('users_count_all', users, settings.TIME_UPDATE_COUNT_USERS)
                
                deals = await admin_database.get_access_deals(session)
                deals_last = await admin_database.get_last_access_deals(session)
                await call.message.answer(text=f"📊 Всего пользователей: {users}\n\n"
                                          f"📍Новых за день: {day}\n"
                                          f"📍Новых за неделю: {week}\n"
                                          f"📍Новых за месяц: {month}\n\n------------------------\n\n"
                                          f"📊 Статистика продаж:\n\n"
                                          f"💰 Весь оборот: {deals}₽\n"
                                          f"💰 За месяц: {deals_last['month']}₽\n"
                                          f"💰 За неделю: {deals_last['week']}₽\n"
                                          f"💰 За день: {deals_last['day']}₽\n\n")
            case 'edittext':
                await call.message.answer('Выберите текст для редактирования', reply_markup=await admin_kb.get_edittext_kb())
    except Exception as ex:
        await call.message.answer(text=f'Error {ex}')



@admin_router.message(F.text == '/rassilka')
async def send_words_(message: Message, session : AsyncSession, state : FSMContext):
    try:
        await message.answer(text='📝 Введите текст для рассылки\nЕсли вы хотите отменить, напишите /clean')
        await state.set_state(adm_state.AdmState.rassilka)
    except Exception as ex:
        await message.answer(text=f'Error {ex}')
    

@admin_router.message(StateFilter(adm_state.AdmState.rassilka))
async def send_words(message: Message, session : AsyncSession, state : FSMContext, bot : Bot):
    try:

        if message.text == '/clean':
            await message.answer(text='⭕ Рассылка отменена')
            await state.clear()
        
        
        else:
            await state.clear()
            if message.photo :
                photo = message.photo[-1].file_id
                text = message.caption
            else:
                photo = None
                text = message.text

            users = await admin_database.get_users(session)
            await message.answer(text='✅ Рассылка запущена')
            count_success = 0
            count_fail = 0
            for user in users:
                try :
                    if message.photo :
                        await bot.send_photo(user, photo, caption=text)
                    else :
                        await bot.send_message(user, text)
                    count_success += 1

                except Exception as ex:
                    count_fail += 1
                    print(ex)

            await message.answer(text=f'✅ Рассылка завершена\n\nПолучили: {count_success}\nНе получили: {count_fail}')
    except Exception as ex:
        print(ex)
    


@admin_router.callback_query(F.data.startswith('edittext'))
async def edit_text(call: CallbackQuery, session : AsyncSession, state : FSMContext):
    try :
        data = call.data.split('_')
        await state.update_data(now_edit=data[1])
        # print(data[1])
        now_text = await admin_database.get_text(data[1], session)
        await state.set_state(adm_state.AdmState.text)
        await call.message.answer(text=f'📝 Введите текст для редактирования или нажмите "отмена"\n\nТекст сейчас:\n{now_text}', 
                                  reply_markup=await admin_kb.get_cancel_kb())

    except Exception as ex:
        print(ex)

@admin_router.callback_query(StateFilter(adm_state.AdmState.text))
async def cancel_hand(call : CallbackQuery, session : AsyncSession, state : FSMContext):
    try :
        await state.clear()
        await state.update_data(now_edit=None)
        await call.message.delete()
        await call.message.answer(text='⭕ Редактирование отменено')
    except Exception as ex:
        print(ex)

@admin_router.message(StateFilter(adm_state.AdmState.text))
async def edit_text_(message: Message, session : AsyncSession, state : FSMContext):
    try :
        data = await state.get_data()
        if data['now_edit'] is None:
            await state.clear()
            await message.answer(text='⭕ Произошла ошибка...')
        else:
            await admin_database.update_text(data['now_edit'], message.text, session)
            await state.clear()
            await state.update_data(now_edit=None)
            await message.answer(text='✅ Редактирование завершено')
    except Exception as ex:
        print(ex)