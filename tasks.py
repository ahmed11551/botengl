from aiogram import Bot
from aiogram.enums.parse_mode import ParseMode
from aiogram.client.default import DefaultBotProperties

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
import asyncio
from utils import (
    get_logger,
)
from utils.database.engine import create_engine
from settings import settings as conf
from utils.services.word_delivery import WordDeliveryService


bot = Bot(token=conf.BOT_TOKEN  , default=DefaultBotProperties(parse_mode=ParseMode.HTML))
engine = create_engine()
async_session = async_sessionmaker(bind=engine, class_=AsyncSession)

# Централизованный сервис доставки слов
delivery_service = WordDeliveryService(bot=bot, session_maker=async_session)
    
logger = get_logger(__name__)


    


async def check_exchanges_status_task():
    """Заглушка: проверка подписок пользователей и месячных уведомлений."""
    return None


async def check_referrals_task():
    """Заглушка: проверка рефералов и выдача подарков."""
    return None



async def send_words_6hours():
    await delivery_service.deliver_for_hours(6)


async def send_words_3hours():
    await delivery_service.deliver_for_hours(3)


async def send_words_2hours():
    await delivery_service.deliver_for_hours(2)



async def main():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(send_words_6hours, trigger=IntervalTrigger(hours=6))
    scheduler.add_job(send_words_3hours, trigger=IntervalTrigger(hours=3))
    scheduler.add_job(send_words_2hours, trigger=IntervalTrigger(hours=2))
    # scheduler.add_job(send_words_2hours, trigger=IntervalTrigger(minutes=1))
    scheduler.add_job(check_exchanges_status_task, trigger=IntervalTrigger(hours=24))
    scheduler.add_job(check_referrals_task, trigger=IntervalTrigger(hours=1))
    scheduler.start()

    while True:
        await asyncio.sleep(1)

async def start():
    # Централизованный сервис доставки слов исключает очереди send_msg/db_worker
    await main()

if __name__ == "__main__":
    logger.info('Tasks started')
    asyncio.run(start())
