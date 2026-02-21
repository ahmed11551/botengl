from typing import Union, Any

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.engine import URL

from settings import settings

BaseModel = declarative_base()



def get_db_url():
    return URL.create(
        drivername='postgresql+asyncpg',
        username=settings.DATABASE_USER,
        password=settings.DATABASE_PASSWORD,
        host=settings.DATABASE_HOST,
        port=settings.DATABASE_PORT,
        database=settings.DATABASE_NAME
    )

url = get_db_url()
# url = f'postgresql+asyncpg://{settings.DATABASE_USER}:{settings.DATABASE_PASSWORD}@{settings.DATABASE_HOST}:{settings.DATABASE_PORT}/{settings.DATABASE_NAME}'
def create_engine() -> AsyncEngine:
    return create_async_engine(url=url, echo=False, pool_pre_ping=True)


def get_session_maker(engine: AsyncEngine) -> async_sessionmaker[Union[AsyncSession, Any]]:
    return async_sessionmaker(bind=engine, class_=AsyncSession, autoflush=True)


async def init_models():
    engine = create_engine()
    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)

engine = create_engine()
async_session_maker = get_session_maker(engine) 

async def get_session() :
    async with async_session_maker() as session:
        yield session


