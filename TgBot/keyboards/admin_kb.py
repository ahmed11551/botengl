from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

from sqlalchemy.ext.asyncio import AsyncSession 



async def start_admin_kb() -> InlineKeyboardButton:
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="Статистика бота", callback_data="admin_users"))
    kb.add(InlineKeyboardButton(text="Редактирование текстов", callback_data="admin_edittext"))

    return kb.as_markup()


async def get_edittext_kb():
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="Старт бота", callback_data="edittext_starttext"))
    kb.add(InlineKeyboardButton(text="Выбор уровня", callback_data="edittext_menugetcategory"))
    kb.add(InlineKeyboardButton(text="О боте", callback_data="edittext_menuhowbot"))
    kb.add(InlineKeyboardButton(text="Услуги бота", callback_data="edittext_menupuytest"))
    kb.add(InlineKeyboardButton(text="Тех. поддержка", callback_data="edittext_menuhelp"))
    kb.add(InlineKeyboardButton(text="Выбор способа оплаты", callback_data="edittext_selectoplata"))
    kb.add(InlineKeyboardButton(text="Выбор вида оплаты", callback_data="edittext_selectpaymethod"))

    kb.adjust(1)
    # kb.add(InlineKeyboardButton(text="⭕ Загрузить обновление", callback_data="edittext_refresh"))
    return kb.as_markup()


async def get_cancel_kb():
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text="Отмена", callback_data="cancel"))
    return kb.as_markup()