from aiogram.types import Message, CallbackQuery, URLInputFile, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram import Router, F,Bot
from aiogram.utils.deep_linking import create_start_link, decode_payload

from datetime import datetime, timedelta, timezone
import re

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

from TgBot.keyboards import user_kb

from payments import create_payment, check_status_payment, create_pay_hash, get_cipher_hash
from settings import settings, menu_puy_test_text
from utils.database import database as crud
from utils import redis_cache , api_currency, UnsplashApiClient, get_photo_size, get_logger
from settings import api_key_list

from aiolimiter import AsyncLimiter
limiter = AsyncLimiter(4, 1)

user_router = Router()

logger = get_logger(__name__)


@user_router.callback_query(F.data.startswith('nextword'))
async def next_word(call: CallbackQuery, session: AsyncSession, bot: Bot):
    try:
        await call.answer()
        data = call.data.split('_')
        userid = int(data[1])
        category_id = int(data[2])

        word_id = await crud.get_last_word(session, userid, category_id)
        if word_id is None:
            await bot.send_message(call.from_user.id, '❌ Ошибка: не найдено текущее слово')
            return

        meta = await crud.get_word_meta(session, int(word_id), int(category_id))
        if meta is None:
            await bot.send_message(call.from_user.id, '❌ Ошибка: не удалось получить данные слова')
            return

        word, sentence, translation = meta

        word_urls_audio = await crud.get_words(session)

        audio = word_urls_audio.get(word)
        if audio is None:
            audio = await redis_cache.get(f"{word}_audio")
            if audio is None:
                from utils.services.sel_s3 import selectel_s3

                audio = await selectel_s3.get_audio_url(word)
                await redis_cache.set(f"{word}_audio", audio, 60 * 20)

        parser = UnsplashApiClient(api_keys=api_key_list)
        try:
            photo = await parser.get_url(word)
        finally:
            try:
                await parser.aclose()
            except Exception:
                pass

        caption = f"📝 Слово: {word} — {translation}\n🔎 Предложение: {sentence}"
        keyboard = await user_kb.next_word_kb(userid, category_id)

        if audio:
            try:
                await bot.send_audio(call.from_user.id, audio)
            except Exception as e:
                logger.info(f'Error in send audio by url in next_word ({word}): {e}')

        if photo and photo != "Invalid":
            try:
                await bot.send_photo(call.from_user.id, photo, caption=caption, reply_markup=keyboard)
            except Exception as e:
                logger.info(f'Error in send photo by url in next_word ({word}): {e}')
                await bot.send_message(call.from_user.id, caption, reply_markup=keyboard)
        else:
            await bot.send_message(call.from_user.id, caption, reply_markup=keyboard)

        await crud.update_last_word(
            bot,
            user_kb.words_restart_kb,
            session,
            call.from_user.id,
            userid,
            int(word_id),
            int(category_id),
        )

    except Exception as e:
        logger.error(f'Error in next_word handler {e}')

async def get_time_word():
    """
    Получаем время следующего слова
    """
    current_time = datetime.now()
    send_times = [9, 12, 18]  # Часы отправки
    next_time = None
    for hour in send_times:
        scheduled_time = current_time.replace(hour=hour, minute=0, second=0, microsecond=0)
        if scheduled_time <= current_time:
            scheduled_time += timedelta(days=1)
        if next_time is None or scheduled_time < next_time:
            next_time = scheduled_time
    time_until_next_word = next_time - current_time
    hours_until_next_word = time_until_next_word.total_seconds() // 3600
    return int(hours_until_next_word)



async def check_active_subscription(session : AsyncSession, user_id):
    """
    Проверяем активна ли подписка
    """
    return True
    subs = await crud.get_subscription(session, user_id)
    if subs is not None:
        current_date = datetime.now(timezone.utc)
        if subs > current_date:
            return True
        else:
            return False
    else:
        return False


@user_router.message(F.text.startswith("/start"))
async def start(message: Message, bot: Bot, session : AsyncSession):

    user_id = message.from_user.id
    username = message.from_user.username
    try:
        referrer_id = re.search(r'\d+', message.text).group(0)
    except:
        referrer_id = None

    # async with limiter:

        # if await redis_cache.get(f'{user_id}') is None:
    user = await crud.get_or_create_user(session, int(user_id), username)

    if user == 'added':
        if referrer_id is not None:
            await crud.add_ref(session, int(user_id), username, int(referrer_id))
    # await redis_cache.set(f'{user_id}', user_id, 60*60)

    await message.answer(text=await crud.get_text('starttext', session), reply_markup=await user_kb.start_kb())

    # await send_words_task()

@user_router.message(F.text == '/set_level')
async def set_level(message: Message):
    try:
        await message.answer(text='⌚ Cколько слов в день хочешь учить?', reply_markup=await user_kb.get_choices_sendwords())
    except Exception as e:
        print(e)

@user_router.callback_query(F.data.startswith('menu'))
async def menu(call: CallbackQuery, session : AsyncSession, bot : Bot):
    """
    Меню.

    Выбираем кнопку в меню
    """
    try :
        await call.answer()
        data = call.data
        match data:
            case 'menu_get_category':
                await call.message.edit_text(text='⌚ Cколько слов в день хочешь учить?', reply_markup=await user_kb.get_choices_sendwords())
            case 'menu_how_bot':
                audio = FSInputFile('media/Road.mp3')
                video = FSInputFile('media/Road.png')
                try:
                    await call.message.edit_text(await crud.get_text('menuhowbot', session), reply_markup=await user_kb.start_kb())
                except Exception as e:
                    pass
                await bot.send_audio(call.from_user.id, audio)
                await bot.send_photo(call.from_user.id, video, caption='📝 Слово: Road - Дорога\n🔎 Предложение: The road to the airport is very busy.')
            case 'menu_puy_test':
                # puy_month_text
                link = await create_start_link(bot,str(call.from_user.id), encode=False)
                await call.message.edit_text(text=menu_puy_test_text(link), reply_markup=await user_kb.get_puy_months_kb())
            case 'menu_help':
                try:
                    await call.message.edit_text(await crud.get_text('menuhelp', session), reply_markup=await user_kb.start_kb())
                except Exception as e:
                    pass
    except Exception as e:
        logger.error(f'Error in menu handler {e}')


@user_router.callback_query(F.data.startswith('send'))
async def select_sendwords_hours(call: CallbackQuery, session : AsyncSession, state : FSMContext):
    try :
        """
        Юзер выбрал часы и выбирает левел
        """
        data = call.data.split('_')
        # hours = 4
        if data[1] == '4': 
            hours = 6
        elif data[1] == '8':
            hours = 3
        elif data[1] == '12':
            hours = 2
        await crud.update_hours(session, call.from_user.id, int(hours))
        await state.update_data(hours=hours)
        await call.message.edit_text(await crud.get_text('menugetcategory', session), reply_markup=await user_kb.get_levels_kb())
    except Exception as e:
        logger.error(f'Error in select_sendwords_hours handler {e}')
        await call.message.answer(f'❌Ошибка при выборе времени отправки слов. Пожалуйста, сообщите об этом администрации')

@user_router.callback_query(F.data.startswith('puymonth'))
async def puy_select(call: CallbackQuery, session : AsyncSession):
    """
    Юзер выбирает месяца подписки
    """
    try :
        await call.answer()
        data = call.data.split('_')
        match data[1]:
            case '1': text = ['1', settings.PRICES_SUBS[0]]
            case '2': text = ['6', settings.PRICES_SUBS[1]]
            case '3': text = ['12', settings.PRICES_SUBS[2]]
        # select_oplata
        await call.message.edit_text(text=await crud.get_text('selectoplata', session), reply_markup=await user_kb.get_wallets_kb(text[0], text[1]))
    except Exception as e:
        logger.error(f'Error in puy_select handler {e}')


@user_router.callback_query(F.data.startswith('puy_wallet'))
async def puy_select_wallet(call: CallbackQuery, session : AsyncSession):
    try :
        """
        Юзер выбирает способ оплаты. Получаем месяца и цены 
        Далее формируется ссылка для оплаты и клавиатура с проверкой платежа
        """
        await call.answer()
        data = call.data.split('_')
        payment_method, month, summa = data[2], data[3], data[4]

        if payment_method == 'yookassa':
            try:
                await call.message.delete()
            except:
                pass
            await call.message.answer(await crud.get_text('selectpaymethod', session), reply_markup=await user_kb.get_yoo_paymethods_kb(payment_method, month, summa))
            
        elif payment_method == 'crypto':
            try:
                await call.message.delete()
            except:
                pass
            await call.message.answer(await crud.get_text('selectpaymethod', session), reply_markup=await user_kb.get_crypto_paymethods_kb(payment_method, month, summa))
    except Exception as e:
        logger.error(f'Error in puy_select_wallet handler {e}')

@user_router.callback_query(F.data.startswith('paymentselect_'))
async def puy_select(call: CallbackQuery, session : AsyncSession):
    try :
        """
        Юзер выбирает способ оплаты. Получаем месяца и цены 
        Далее формируется ссылка для оплаты и клавиатура с проверкой платежа
        """
        await call.answer()

        pay_cache = await redis_cache.get(f'pay_{call.from_user.id}')
        if pay_cache is None:

            data = call.data.split('_')
            pay_method, month, summa, method_2 = data[1], data[2], data[3], data[4]
            user = await crud.get_user(session, call.from_user.id)


            rubles = float(summa)

            if method_2 == 'bank': method_2 = 'bank_card'
            if pay_method == 'crypto': 
                usdt_rate = await api_currency.get_usdt_cache(redis_cache, summa)
                summa = await api_currency.get_rubles_forusdt(summa, usdt_rate)
                rubles_ = float(usdt_rate) * float(summa)
                rubles = f'{float(rubles_):.2f}'


            pay_ : dict = await create_payment(summa, f'Оплата подписки на {month} месяцев', pay_method, method_2)

            if pay_method == 'yookassa':
                pay = pay_[0][pay_method]['generate_link']  
            else: 
                pay = pay_[method_2]['generate_link']
            pay_hash, link = pay[0], pay[1]

            try:
                await crud.create_deal(session, float(rubles), method_2, str(pay_hash), user[1] )
            except Exception as ex:
                await call.message.answer(f'❌ Ошибка при создании платежа. Пожалуйста, повторите попытку')
                logger.error(f'Error in create deal {ex} || {float(rubles)} rub | {method_2} | {str(pay_hash)} | {user[1]}')
                return False

            cipher_hash = await create_pay_hash(redis_cache, pay_hash)
            if pay_method == 'yookassa':
                await call.message.edit_text(f'🏷️ <b>Время оплаты {settings.TIME_CARD} минут</b>', reply_markup=await user_kb.get_checkpayment_kb(cipher_hash, link, pay_method, month, summa))
            elif pay_method == 'crypto':
                await call.message.edit_text(f'🏷️ <b>Время оплаты {settings.TIME_CRYPTO} минут</b>', reply_markup=await user_kb.get_checkpayment_kb(cipher_hash, link, method_2, month, summa))


            await redis_cache.set(f'pay_{call.from_user.id}', 'pay', ex=settings.AWAIT_PAY)
            logger.info(f'User {user[0]} | {user[2]} create puyment: {pay_method} | {rubles} rub | {month} month')
        else:
            await call.message.answer('❌ <i>Пожалуйста, не спамь</i>')

    except Exception as e:
        logger.error(f'Error in puy_select handler {e}')


@user_router.callback_query(F.data.startswith('payment_check_') | F.data.startswith('payment_cancel_'))
async def puy_wallet_check(call: CallbackQuery, session : AsyncSession, bot : Bot):
    try :
            """
            Проверяем выполнился ли платеж или нет
            """
            data = call.data.split('_')
            cipher_hash, payment, month, summa = data[2], data[3], data[4], data[5]

            pay_hash = await get_cipher_hash(redis_cache, cipher_hash)
            
            # print(pay_hash)

            pay = await check_status_payment(pay_hash, payment) # словарь с ответом
            if payment == 'yookassa':
                status = pay[0][payment]['status'] 
                # print(f'STATUS : {status}')
            else:
                status = pay[payment]['status']
                # print(f'STATUS : {status}')

            match data[1]:
                case 'check':
                    " Проверяем платеж в указанном платежнике с указанным хэшем"
                    # status = True
                    if status : # status
                        try:
                            await call.message.delete()
                            try:
                                await crud.set_subscription(session, int(month), call.from_user.id)
                            except Exception as ex:
                                logger.error(f'Error in set subscription  ( user paided, but error ) {ex}')
                            await call.message.answer(f'📝 Твоя подписка продлена на {month} месяцев\n\nID платежа: {pay_hash}')
                            # отправляем меню
                            await call.message.answer(text=await crud.get_text('starttext', session), reply_markup=await user_kb.start_kb())
                            logger.info(f'User {call.from_user.id} | @{call.from_user.username} purchased subscription {month} months')
                            try:
                                await crud.update_deal(session, str(pay_hash) )
                            except Exception as ex:
                                logger.error(f'Error in update deal  ( user paided, but error ) {ex}')
                                return await call.message.answer(f'❌ Ошибка при обновлении платежа. Пожалуйста, повторите попытку')
                        except Exception as ex:
                            logger.error(f'Error in puy_wallet_check handler ( user paided, but error ) {ex}')
                            await call.message.answer(f'❌Ошибка... Пожалуйста, повторите позже\n\n ID платежа: {pay_hash}')
                    else :
                        await call.answer('❌ Ты еще не оплатил...')

                case 'cancel':
                    await call.message.answer(f'❌ Отменили платеж: {pay_hash}')
                    await call.message.delete()
                    logger.info(f'User {call.from_user.id} | @{call.from_user.username} canceled payment {pay_hash} | {month} months')

    except Exception as e:
        logger.error(f'Error in puy_wallet_check handler {e}')




@user_router.callback_query( F.data.startswith('categoryset') )
async def set_level(call: CallbackQuery, session : AsyncSession):
    """
    Обновление уровня юзера
    Человек выбрал свой уровень. Далее ему идет выбор категорий из его уровня

    """
    try :
        await call.answer()
        data = call.data.split('_')
        level_name = data[1]

        # print(f' {level_name}')
        level_id = await redis_cache.get(f'level_{level_name}')
        if level_id is None:
            level_id = await crud.get_level(session, level_name)
            await redis_cache.set(f'level_{level_name}', level_id, 60*60)
            
        await crud.set_level(session, call.from_user.id, level_id)

        await call.message.edit_text(text=f'📝 Ты выбрал уровень {level_name}\nВыбери категорию 👇', reply_markup=await user_kb.get_categories_kb(session, int(level_id)))
    
    except Exception as e:
        logger.error(f'Error in set_level handler {e}')


@user_router.callback_query(F.data.startswith('categorywords_next_'))
async def process_next_page(call: CallbackQuery, session : AsyncSession):
    """
    Пагинация категорий уровня
    """
    page = int(call.data.split('_')[-1]) or 1  # Получаем номер следующей страницы
    await call.message.edit_text(text=f'Страница {page}',reply_markup=await user_kb.get_categories_kb(session, 1, page))
    # Отправляем клавиатуру
    await call.answer()  # Подтверждаем нажатие кнопки


@user_router.callback_query(F.data.startswith('categorywords_prev_'))
async def process_prev_page(call: CallbackQuery, session : AsyncSession):
    """
    Пагинация категорий уровня
    """
    page = int(call.data.split('_')[-1])  # Получаем номер предыдущей страницы
    await call.message.edit_text(text=f'Страница {page}',reply_markup=await user_kb.get_categories_kb(session, 1, page))
    # Отправляем клавиатуру
    await call.answer()  # Подтверждаем нажатие кнопки

@user_router.callback_query( F.data.startswith('categorywords') )
async def category_words(call: CallbackQuery, session : AsyncSession, bot : Bot, state : FSMContext):
    """
    Выбор категории смотря на выбранный уровень юзера
    """
    try:
        data = call.data.split('_')
        state_data = await state.get_data()
        category_name_ = data[1:-1]
        level_id = data[-1]
        try:
            next_word_time = state_data['hours']
        except KeyError:
            try:
                await call.message.delete()
            except:
                pass
            await call.message.answer(text=f'❌ Ошибка. Попробуй снова')
            return False
        word = None

        if len(category_name_) > 1:
            category_name = ' '.join(category_name_)
        else:
            category_name = category_name_[0]

        # try:
        update_category, category_id = await crud.set_category(session, call.from_user.id, category_name, level_id)
        user = await crud.get_user(session, call.from_user.id)
        userid = user[1]
        active_subs = await check_active_subscription(session, call.from_user.id)
        last_word_user = await crud.get_last_word(session, userid, category_id)
        word_urls_audio = await crud.get_words(session)


        if last_word_user is None:
            word = await crud.set_last_word(session, userid, category_id)

        users = await crud.get_users_with_last_words_all(session) 
        # except Exception as e:
        #     logger.error('361 str in session.begin on category_words function ')

        for user in users:
            if int(user[1]) == int(userid):
                user_id, userid, cat_id, word_id, cat_name, word, sentence, translation = user

        await call.message.edit_text(text=f'🏷️ <b>Ты выбрал категорию {category_name}</b>', reply_markup=await user_kb.start_kb())
        if active_subs:
            # Получаем URL аудио и фото (логика из WordDeliveryService)
            parser = UnsplashApiClient(api_keys=api_key_list)
            photo_cache = {}
            
            # Получаем аудио
            audio = word_urls_audio.get(word)
            if audio is None:
                audio = await redis_cache.get(f"{word}_audio")
                if audio is None:
                    from utils.services.sel_s3 import selectel_s3
                    audio = await selectel_s3.get_audio_url(word)
                    await redis_cache.set(f"{word}_audio", audio, 60 * 20)
            
            # Получаем фото
            photo = photo_cache.get(word)
            if photo is None:
                photo = await parser.get_url(word)
                photo_cache[word] = photo
            
            photo_size = await get_photo_size(photo)
            if photo_size:
                logger.info(f'Photo size before send | word="{word}" | bytes={photo_size} | url={photo}')
            else:
                logger.info(f'Photo size before send | word="{word}" | size=unknown | url={photo}')
            
            # Формируем файлы для отправки
            audio_phile = None
            photo_phile = None
            try:
                if audio:
                    audio_phile = URLInputFile(audio, filename=f"{word}.mp3")
            except Exception:
                audio_phile = None
            try:
                if photo:
                    photo_phile = URLInputFile(photo, filename=f"{word}.jpg")
            except Exception:
                photo_phile = None
            
            # Отправляем медиа
            try:
                if audio_phile:
                    await bot.send_audio(user_id, audio_phile)
            except Exception as e:
                logger.info(f'Error in send audio after change category ({word}): {e}')
            
            caption = f"📝 Слово: {word} — {translation}\n🔎 Предложение: {sentence}"
            next_kb = await user_kb.next_word_kb(userid, category_id)
            if photo and photo != "Invalid":
                try:
                    await bot.send_photo(user_id, photo, caption=caption, reply_markup=next_kb)
                except Exception as e:
                    logger.info(f'Error in send photo by url after change category ({word}): {e}')
                    if photo_phile:
                        try:
                            await bot.send_photo(user_id, photo_phile, caption=caption, reply_markup=next_kb)
                        except Exception as e2:
                            logger.info(f'Error in send photo file after change category ({word}): {e2}')
                            await bot.send_message(user_id, caption, reply_markup=next_kb)
                    else:
                        await bot.send_message(user_id, caption, reply_markup=next_kb)
            else:
                await bot.send_message(user_id, caption, reply_markup=next_kb)
            
            try:
                await parser.aclose()
            except Exception:
                pass
            new_word = await crud.get_next_word(session, userid, word_id, category_id)
            if new_word is False:
                await call.message.answer(text='📝 Слова в выбранной категории закончились. Пожалуйста, смени категорию.')
            else:
                await call.message.answer(text=f'📝 Твое следующее слово: {new_word}\nДо отправки осталось: {next_word_time} часов')
        else:
            await call.message.answer(text=f"«Упс! Твоя подписка неактивна. Оформи подписку, чтобы начать пользоваться ботом»") 


    except SQLAlchemyError as e:
        logger.error(f'SQLALCHEMY ERROR in category_words handler {e}')
        await call.message.answer(text=f"❌ Произошла непридвиденная ошибка... Пожалуйста, сообщите администрации")

@user_router.callback_query( F.data.startswith('taskwords') )
async def task_words(call: CallbackQuery, session : AsyncSession):
    try:
        
        data = call.data.split('_')
        func, userid, cat_id = data[1], data[2], data[3]
        
        if func == 'new':
            await call.message.edit_text(text='⌚ Пожалуйста, выберите время и кол-во для отправки слов', reply_markup=await user_kb.get_choices_sendwords())
        elif func == 'restart':
            try:
                await crud.restart_words(session, int(userid), int(cat_id) )
                notif = await crud.delete_notification(session, int(userid), int(cat_id) )
                await call.message.edit_text(f'✅ Вы успешно перезапустили категорию')
                logger.info(f'User {userid} restarted category {cat_id}')
            except SQLAlchemyError as e:
                logger.error(f'SQLALCHEMY ERROR in task_words handler {e}')
                await call.message.answer(text=f"❌ Произошла непридвиденная ошибка... Пожалуйста, сообщите администрации")
    except Exception as e:
        print(e)
        logger.error(f'Error in task_words handler {e}')

@user_router.callback_query(F.data.startswith('back'))
async def back(call: CallbackQuery, session : AsyncSession):
    try :
        data = call.data.split('_')
        match data[1]:
            case 'menu':
                await call.message.edit_text(text=await crud.get_text('starttext', session), reply_markup=await user_kb.start_kb())
            case 'payments':
                await call.message.edit_text(text=await crud.get_text('starttext', session), reply_markup=await user_kb.start_kb())
            case 'hours':
                await call.message.edit_text(text='⌚ Cколько слов в день хочешь учить?', reply_markup=await user_kb.get_choices_sendwords())
            case 'level':
                await call.message.edit_text(text=await crud.get_text('menugetcategory', session), reply_markup=await user_kb.get_levels_kb())
    except Exception as e:
        print(e)
