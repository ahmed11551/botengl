from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import BotCommand, BotCommandScopeDefault, InlineKeyboardButton
from aiogram import Bot

from sqlalchemy.ext.asyncio import AsyncSession 

from utils.database import database as crud
from utils import redis_cache

back_button = lambda text: InlineKeyboardButton(text='🔙 Назад', callback_data=f"back_{text}")
back_button_2 = lambda text: InlineKeyboardButton(text='▶️ В меню', callback_data=f"back_{text}")

async def start_kb():
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="👤 Профиль 👤", callback_data="profile"))
    kb.add(InlineKeyboardButton(text="📝 Старт 📝", callback_data="menu_get_category"))
    kb.add(InlineKeyboardButton(text="🔽 Что умеет этот бот 🔽", callback_data="menu_how_bot"))
    kb.add(InlineKeyboardButton(text="⚙️ Поддержка ⚙️", callback_data="menu_help"))
    kb.adjust(1)
    return kb.as_markup()


async def get_levels_kb():
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="1️⃣ Базовый", callback_data="categoryset_Базовый"))
    kb.add(InlineKeyboardButton(text="2️⃣ Продвинутый", callback_data="categoryset_Продвинутый"))
    kb.add(back_button('hours'))
    kb.adjust(1)
    return kb.as_markup()


async def get_choices_sendwords():
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text='4 слова', callback_data='send_4'))
    kb.add(InlineKeyboardButton(text='8 слов', callback_data='send_8'))
    kb.add(InlineKeyboardButton(text='12 слов', callback_data='send_12'))
    kb.add(back_button('menu'))
    kb.adjust(1)
    return kb.as_markup()

async def get_categories_kb(session : AsyncSession, level_id, page=1):
    kb = InlineKeyboardBuilder()

    categories = await redis_cache.get(f'categorieswords_{level_id}')
    if categories is None:
        categories = await crud.get_categories(session , level_id)
        await redis_cache.set(f'categorieswords_{level_id}', categories, 60 )

    if level_id == 1 or level_id == '1':
        # Параметр для количества отображаемых категорий
        if page == 1:
            items_per_page = 5
        elif page == 2:
            items_per_page = 3
        else:
            items_per_page = 6
        
        # Вычисляем индекс начала и конца для текущей страницы
        start_index = (page - 1) * items_per_page
        end_index = start_index + items_per_page
        
        # Получаем нужные категории для текущей страницы
        categories_to_display = categories[start_index:end_index]
        # print(categories_to_display)
        
        for i in categories_to_display:
            i_underscore = i.replace(' ', '_')
            # print(i_underscore)
            kb.add(InlineKeyboardButton(text=f"{i}", callback_data=f"categorywords_{i_underscore}_{level_id}"))

        if end_index < len(categories):  # Если есть следующая страница
            next_page = page + 1
            kb.add(InlineKeyboardButton(text="Далее 🔜", callback_data=f"categorywords_next_{next_page}"))
        if page > 1:  # Если не на первой странице
            prev_page = page - 1
            kb.add(InlineKeyboardButton(text="🔙 Назад", callback_data=f"categorywords_prev_{prev_page}"))
        kb.add(back_button_2('level'))
    else:
        kb.adjust(1)
        for i in categories:
            i_underscore = i.replace(' ', '_')
            kb.add(InlineKeyboardButton(text=f"{i}", callback_data=f"categorywords_{i_underscore}_{level_id}"))
        kb.add(back_button('level'))

    kb.adjust(1)
    return kb.as_markup()



async def get_puy_months_kb():
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="1️⃣ месяц", callback_data="puymonth_1"))
    kb.add(InlineKeyboardButton(text="6️⃣ месяцев", callback_data="puymonth_2"))
    kb.add(InlineKeyboardButton(text="1️⃣2️⃣ месяцев", callback_data="puymonth_3"))
    kb.add(back_button('menu'))
    kb.adjust(1)
    return kb.as_markup()


async def get_wallets_kb(month, summa):
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="💳 YouKassa (SberPay / Юкасса)", callback_data=f"puy_wallet_yookassa_{month}_{summa}"))
    kb.add(InlineKeyboardButton(text="🔐 USDT", callback_data=f"puy_wallet_crypto_{month}_{summa}"))
    kb.add(back_button('menu'))
    kb.adjust(1)
    return kb.as_markup()


async def get_yoo_paymethods_kb(pay_method, month, summa):
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="🟢 SberPay", callback_data=f"paymentselect_{pay_method}_{month}_{summa}_sberbank"))
    kb.add(InlineKeyboardButton(text="💳 Карта", callback_data=f"paymentselect_{pay_method}_{month}_{summa}_bank_card"))
    kb.add(back_button('payments'))
    kb.adjust(1)
    return kb.as_markup()



async def get_crypto_paymethods_kb(pay_method, month, summa):
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="🔐 CryptoWallet", callback_data=f"paymentselect_{pay_method}_{month}_{summa}_cryptowallet"))
    kb.add(InlineKeyboardButton(text="🔗 CryptoBot", callback_data=f"paymentselect_{pay_method}_{month}_{summa}_cryptobot"))
    kb.add(back_button('payments'))
    kb.adjust(1)
    return kb.as_markup()

async def get_checkpayment_kb(pay_hash, link, payment, month, summa):
    """
    Return: Payment _ Check or Cancel _ PayHash _ Link _ Payment _ Month _ Summa
    Check or Cancel = [1]
    PayHash = [2]
    Link = [3]
    Payment = [4]
    Month = [5]
    Summa = [6]
    """
    kb = InlineKeyboardBuilder()
    # print(f'PayHash : {pay_hash}, Link : {link}, Payment : {payment}, Month : {month}, Summa : {summa}')
    kb.add(InlineKeyboardButton(text="💰 Оплатить", url=link))
    kb.add(InlineKeyboardButton(text="🔎 Проверить платеж", callback_data=f"payment_check_{pay_hash}_{payment}_{month}_{summa}"))
    kb.add(InlineKeyboardButton(text="⭕ Отменить платеж", callback_data=f"payment_cancel_{pay_hash}_{payment}_{month}_{summa}"))
    kb.adjust(1)
    return kb.as_markup()


async def words_restart_kb(userid, category_id, word_id):
    """
    Return: TaskWords _ New or Restart _ UserID (PM) _ CategoryID _ WordID
    New or Return = [1]
    UserID = [2]
    CategoryID = [3]
    WordID = [4]
    """
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="✅ Новая категория", callback_data=f"taskwords_new_{userid}_{category_id}"))
    kb.add(InlineKeyboardButton(text="⚙️ Повторить старую", callback_data=f"taskwords_restart_{userid}_{category_id}"))
    kb.adjust(1)
    return kb.as_markup()


async def next_word_kb(userid: int, category_id: int):
    kb = InlineKeyboardBuilder()
    kb.add(
        InlineKeyboardButton(
            text="⏭ Следующее слово",
            callback_data=f"nextword_{userid}_{category_id}",
        )
    )
    kb.adjust(1)
    return kb.as_markup()


async def set_commands_bot(bot : Bot):
    commands = [BotCommand(command='start', description='Старт'),
                BotCommand(command='set_level', description='Изменить уровень'), ]
    await bot.set_my_commands(commands, BotCommandScopeDefault())

