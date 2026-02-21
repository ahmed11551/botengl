from redis.asyncio import Redis
from redis.exceptions import RedisError
import json

from settings import settings

from datetime import datetime


async def get_instance(json_value):
        if isinstance(json_value, str) or isinstance(json_value, datetime) or isinstance(json_value, int) or isinstance(json_value, float):
            return True


class RedisCache:
    def __init__(self, host='localhost', port=6379, db=0):
        self.client: Redis = Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=db)

    async def set(self, key, value, ex=settings.REDIS_EXPIRE):
        # Сериализация значения в JSON, сохраняя datetime объекты как строки
        serialized_value = json.dumps(await self.serialize(value))
        await self.client.set(key, serialized_value, ex=ex)

    async def setnx(self, key, value, ex=settings.REDIS_EXPIRE):
        """Атомарная установка ключа, если не существует (idempotency/lock).
        Возвращает True, если ключ был установлен, иначе False.
        """
        try:
            serialized_value = json.dumps(await self.serialize(value))
            # nx=True делает операцию атомарной: только если ключ отсутствует
            return bool(await self.client.set(name=key, value=serialized_value, ex=ex, nx=True))
        except RedisError:
            return False

    async def get(self, key):
        value = await self.client.get(key)
        if value is not None:
            return await self.deserialize(json.loads(value))
        return None


    async def delete(self, key):
        try:
            await self.client.delete(key)
            return key
        except RedisError:
            pass


    async def serialize(self, obj):
        """Рекурсивно сериализует объекты, преобразуя datetime в строки."""
        if isinstance(obj, dict):
            return {key: await self.serialize(val) for key, val in obj.items()}
        elif isinstance(obj, list):
            return [await self.serialize(item) for item in obj]
        elif isinstance(obj, datetime):
            return obj.isoformat()  # Преобразуем datetime в строку
        return obj  # Возвращаем объект, если он не datetime и не коллекция


    async def deserialize(self, obj):
        """Рекурсивно десериализует объекты, преобразуя строки обратно в datetime."""
        if isinstance(obj, dict):
            return {key: await self.deserialize(val) for key, val in obj.items()}
        elif isinstance(obj, list):
            return [await self.deserialize(item) for item in obj]
        elif isinstance(obj, str):
            try:
                return datetime.fromisoformat(obj)  # Преобразуем строку обратно в datetime
            except ValueError:
                return obj  # Возвращаем строку, если преобразование не удалось
        return obj  




redis_cache = RedisCache()
