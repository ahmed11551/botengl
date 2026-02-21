from typing import Optional, Dict, Tuple

from aiogram import Bot
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import URLInputFile

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from utils.database import database as crud
 
from utils.services.redis_cache import redis_cache
from utils.services.sel_s3 import selectel_s3
from utils.services.photo import UnsplashApiClient, get_photo_size
from utils.logger import get_logger
from TgBot.keyboards import user_kb
from settings import api_key_list


class WordDeliveryService:
    """
    Центральный сервис доставки слов: получает список пользователей, 
    подготавливает медиа, отправляет, двигает прогресс (last_words), 
    предотвращает дубликаты через idempotency-ключи в Redis.
    """

    def __init__(self, bot: Bot, session_maker: async_sessionmaker[AsyncSession]):
        self.bot = bot
        self.session_maker = session_maker
        self.logger = get_logger(__name__)

    async def _chat_is_available(self, user_id: int) -> bool:
        try:
            await self.bot.send_chat_action(chat_id=user_id, action=ChatAction.TYPING)
            return True
        except TelegramForbiddenError as e:
            self.logger.info(f"skip user={user_id} (bot blocked/forbidden): {e}")
            return False
        except TelegramBadRequest as e:
            if "chat not found" in str(e).lower():
                self.logger.info(f"skip user={user_id} (chat not found): {e}")
                return False
            self.logger.error(f"chat check error user={user_id}: {e}")
            return False
        except Exception as e:
            self.logger.error(f"chat check error user={user_id}: {e}")
            return False

    async def _get_urls(
        self,
        word_name: str,
        word_urls_audio: Dict[str, Optional[str]],
        photo_cache: Dict[str, Optional[str]],
        photo_client: Optional[UnsplashApiClient],
    ) -> Tuple[Optional[str], Optional[str]]:
        audio = word_urls_audio.get(word_name)
        photo = photo_cache.get(word_name)

        if audio is None:
            audio = await redis_cache.get(f"{word_name}_audio")
            if audio is None:
                audio = await selectel_s3.get_audio_url(word_name)
                await redis_cache.set(f"{word_name}_audio", audio, 60 * 20)

        if photo is None and photo_client is not None:
            url = await photo_client.get_url(word_name)
            photo_cache[word_name] = url
            photo = url

        return audio, photo

    async def _make_files(self, audio: Optional[str], photo: Optional[str], word_name: str) -> Tuple[Optional[URLInputFile], Optional[URLInputFile]]:
        audio_file = None
        photo_file = None
        try:
            if audio:
                audio_file = URLInputFile(audio, filename=f"{word_name}.mp3")
        except Exception:
            audio_file = None
        try:
            if photo:
                photo_file = URLInputFile(photo, filename=f"{word_name}.jpg")
        except Exception:
            photo_file = None
        return audio_file, photo_file

    async def deliver_for_hours(self, hours: int) -> bool:
        async with self.session_maker() as session:
            users = await crud.get_users_with_last_words(session, hours)
            words = await crud.get_words(session)  # dict: word -> url_audio

        photo_cache: Dict[str, Optional[str]] = {}
        photo_client = UnsplashApiClient(api_keys=api_key_list)

        try:
            for user in users:
                user_id, userid, cat_id, word_id, cat_name, word_name, sentence, translation = user

                # если чат недоступен — не тратим лимиты Unsplash/S3/Redis
                if not await self._chat_is_available(int(user_id)):
                    continue

                # завершённая категория — пропускаем
                async with self.session_maker() as session:
                    _notif = await crud.get_notification(session, userid, cat_id)
                    if _notif is not None:
                        continue

                # идемпотентность на запись
                idem_key = f"send:{userid}:{cat_id}:{word_id}"
                acquired = await redis_cache.setnx(idem_key, 1, ex=60 * 60)
                if not acquired:
                    # уже обрабатывается/обработано
                    continue

                try:
                    audio, photo = await self._get_urls(word_name, words, photo_cache, photo_client)

                    # если в БД не было url_audio, но мы его получили — сохраним
                    if (words.get(word_name) in (None, "") ) and audio:
                        async with self.session_maker() as session:
                            try:
                                await crud.save_urls_word(session, word_name, audio)
                                words[word_name] = audio
                            except Exception as e:
                                self.logger.error(f"save_urls_word error: {e}")

                    size = await get_photo_size(photo)
                    if size:
                        self.logger.info(f'Photo size before send | word="{word_name}" | bytes={size} | url={photo}')
                    else:
                        self.logger.info(f'Photo size before send | word="{word_name}" | size=unknown | url={photo}')

                    audio_file, photo_file = await self._make_files(audio, photo, word_name)

                    # отправка
                    if audio:
                        try:
                            await self.bot.send_audio(user_id, audio)
                        except TelegramForbiddenError as e:
                            self.logger.info(f"skip user={user_id} during send_audio (bot blocked/forbidden): {e}")
                            continue
                        except TelegramBadRequest as e:
                            if "chat not found" in str(e).lower():
                                self.logger.info(f"skip user={user_id} during send_audio (chat not found): {e}")
                                continue
                            self.logger.error(f"send audio by url bad request: {e}")
                        except Exception as e:
                            self.logger.error(f"send audio by url error: {e}")
                            if audio_file:
                                try:
                                    await self.bot.send_audio(user_id, audio_file)
                                except Exception as e2:
                                    self.logger.error(f"send audio file error: {e2}")

                    caption = f"📝 Слово: {word_name} — {translation}\n🔎 Предложение: {sentence}"
                    next_kb = await user_kb.next_word_kb(userid, cat_id)
                    if photo:
                        try:
                            await self.bot.send_photo(user_id, photo, caption=caption, reply_markup=next_kb)
                        except TelegramForbiddenError as e:
                            self.logger.info(f"skip user={user_id} during send_photo (bot blocked/forbidden): {e}")
                            continue
                        except TelegramBadRequest as e:
                            if "chat not found" in str(e).lower():
                                self.logger.info(f"skip user={user_id} during send_photo (chat not found): {e}")
                                continue
                            self.logger.error(f"send photo by url bad request: {e}")
                        except Exception as e:
                            self.logger.error(f"send photo by url error: {e}")
                            if photo_file:
                                try:
                                    await self.bot.send_photo(user_id, photo_file, caption=caption, reply_markup=next_kb)
                                except TelegramForbiddenError as e2:
                                    self.logger.info(
                                        f"skip user={user_id} during send_photo file (bot blocked/forbidden): {e2}"
                                    )
                                    continue
                                except TelegramBadRequest as e2:
                                    if "chat not found" in str(e2).lower():
                                        self.logger.info(
                                            f"skip user={user_id} during send_photo file (chat not found): {e2}"
                                        )
                                        continue
                                    self.logger.error(f"send photo file bad request: {e2}")
                                except Exception as e2:
                                    self.logger.error(f"send photo file error: {e2}")
                                    await self.bot.send_message(user_id, caption, reply_markup=next_kb)
                            else:
                                await self.bot.send_message(user_id, caption, reply_markup=next_kb)
                    else:
                        await self.bot.send_message(user_id, caption, reply_markup=next_kb)

                    # продвигаем слово (в одной транзакции)
                    async with self.session_maker() as session:
                        await crud.update_last_word(self.bot, user_kb.words_restart_kb, session, user_id, userid, word_id, cat_id)

                except Exception as e:
                    self.logger.error(f"deliver_for_hours error (user={user_id}, word={word_name}): {e}")
                    continue
        finally:
            try:
                await photo_client.aclose()
            except Exception:
                pass

        self.logger.info("WordDeliveryService: done")
        return True
