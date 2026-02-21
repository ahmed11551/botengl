from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, insert, select, update, ScalarResult, func, case

from typing import Union, List
from datetime import datetime, timedelta, timezone

from .models import User, Level, Category, LastWord, Word, Deal, Text, Referral, Notifications

import pytz
import logging
from typing import List

from ..services.redis_cache import redis_cache

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
handler = logging.FileHandler(f'logs/bot.log')
handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))

# User queries


class UserDB : 
    

    async def get_or_create_user(self, session: AsyncSession, user_id: int, username: str) -> User:
        """
        Return User or None if user already exists
        """
        async with session.begin():
            result = await session.execute(
                select(User).where(User.user_id == user_id)
            )
            user: User = result.scalar_one_or_none()

            if user is None:
                user = User(
                    user_id=user_id,
                    username=username,
                    get_gift=False
                )
                await session.merge(user) 
                return 'added'
            # await session.commit()

            return user

    async def get_users(self, session: AsyncSession):
        """
        Return: [ user_id, user_id, user_id, ... ]
        """
        async with session.begin() :
            users_all = await session.execute(select(User.user_id))
            users =  users_all.scalars().all()

            return users
    
    async def get_users_filter(self, session : AsyncSession, *args):
        users_all = await session.execute(select(User.user_id).where(*args))
        users =  users_all.scalars().all()
        return users
        
    async def update_user(self, session: AsyncSession, user_id: int, **kwargs):
        async with session.begin() :
            stmt = update(User).where(User.user_id == user_id).values(**kwargs)
            await session.execute(stmt)
            await session.commit()

    async def get_user(self, session: AsyncSession, user_id):
        """
        Return: [ user_id, userid, username, subscription_end_date, level_id, category_id ]
        """
        spisok = await redis_cache.get(f'{user_id}_info')
        if spisok is not None:
            return spisok
        else:
            user_ = await session.execute(select(User.user_id, User.id, User.username, User.subscription_end_date, User.level_id, User.category_id).where(User.user_id == user_id))
            user =  user_.first()
            if user is None:
                return None
            else:
                user_id, userid, username, subscription_end_date, level_id, category_id = user
                spisok = [user_id, userid, username, subscription_end_date, level_id, category_id]
                await redis_cache.set(f'{user_id}_info', spisok)
                return spisok

    async def get_user_referrals(self, session: AsyncSession, user_id):
        count  = await session.execute(select(func.count(Referral.user_id)).where(Referral.referrer_id == user_id))
        return count.scalar_one_or_none()
            
    async def get_users_with_last_words(self, session: AsyncSession, hours) :
        """
        Получаем юзеров и их последние слова

        Пример выходных данных: [('Юзер Ид', 'Категория_ИД', 'Слово_ИД', 'Категория_ИМЯ','Слово_ИМЯ')]

        """
        current_time = datetime.now(timezone.utc)  # Получаем текущее время в формате UTC
        results = await session.execute(
            select(
                User.user_id,
                User.id,
                Category.id.label('category_id'),  # Добавляем ID категории
                Word.id.label('word_id'),           # Добавляем ID слова
                Category.name.label('category_name'),
                Word.word.label('last_word'),
                Word.sentence.label('sentence'),
                Word.translation.label('translation'),
            ).distinct()
            .join(LastWord, User.id == LastWord.user_id)
            .join(Category, LastWord.category_id == Category.id)
            .join(Word, LastWord.word_id == Word.id)
            # .where(User.subscription_end_date >= current_time)  # Проверяем, что подписка активна
            .where(User.category_id == Category.id)  # Эта строка не нужна, так как связи уже установлены
            .where(User.words_time == int(hours))
        )
        
        # Получаем все результаты, если необходимо
        return results.all()

    async def get_users_with_last_words_all(self, session: AsyncSession) :
        current_time = datetime.now()
        results = await session.execute(
            select(
                User.user_id, User.id, Category.id.label('category_id'),  # Добавляем ID категории
                Word.id.label('word_id'), Category.name.label('category_name'), Word.word.label('last_word'),
                Word.sentence.label('sentence'), Word.translation.label('translation'), ).distinct()
            .join(LastWord, User.id == LastWord.user_id).join(Category, LastWord.category_id == Category.id)
            .join(Word, LastWord.word_id == Word.id)
            # .where(User.subscription_end_date >= current_time)
            .where(User.category_id == Category.id)  
        )
        
        # Получаем все результаты, если необходимо
        return results.all()

    async def get_premium_users(self, session: AsyncSession):
        """
        Получаем всех юзеров с активной подпиской
        """
        # async with session.begin() :
        users_all = await session.execute(
            select(User.user_id)
            # .where(User.subscription_end_date > datetime.now())
        )
        users =  users_all.scalars().all()

        return users
        

        
    async def get_premiums_inactive(self, session: AsyncSession):
        """
        Получаем всех юзеров у которых до окончания подписки осталось 1 \ 3 \ 7 дня
        """
        users_1_day = await session.execute(select(User.user_id).where(User.subscription_end_date - datetime.now() <= timedelta(days=1)))
        users_3_day = await session.execute(select(User.user_id).where(User.subscription_end_date - datetime.now() <= timedelta(days=3)))
        users_7_day = await session.execute(select(User.user_id).where(User.subscription_end_date - datetime.now() <= timedelta(days=7)))

        return {'day': users_1_day.scalars().all(), '3day': users_3_day.scalars().all(), 'week': users_7_day.scalars().all()}


    async def get_users_subdelay(self, session: AsyncSession):
        """
        Получаем всех юзеров у кого закончилась подписка
        :: Return: [ user_id, user_id, user_id, ... ]
        """
        # async with session.begin() :
        users = await session.execute(select(User.user_id).where(User.subscription_end_date < datetime.now()))
        users_ =  users.scalars().all()

        return users_
    
    async def get_users_subdelay_3_days(self, session: AsyncSession):
        """
        Получаем всех юзеров у которых до окончания подписки осталось 3 дня
        """
        users = await session.execute(select(User.user_id).where(User.subscription_end_date - datetime.now() <= timedelta(days=3)))
        users_ =  users.scalars().all()

        return users_

        

    async def set_subscription(self, session, month, user_id):
        # Получаем текущую дату и дату окончания подписки с учетом временной зоны
        timezone = pytz.timezone('Europe/Moscow')  
        current_date = datetime.now(timezone)

        result = await session.execute(select(User.subscription_end_date).where(User.user_id == user_id))
        subscription_end_date = result.scalar_one_or_none()

        # Приводим subscription_end_date к нужному формату (если это offset-aware)
        if subscription_end_date is not None:
            subscription_end_date = subscription_end_date.replace(tzinfo=timezone)

        if subscription_end_date is None or subscription_end_date < current_date:
            # Подписка истекла, устанавливаем новую дату окончания
            new_subscription_end_date = current_date + timedelta(days=month * 30)
        else:
            # Подписка еще активна, добавляем месяцы к текущей дате окончания
            new_subscription_end_date = subscription_end_date + timedelta(days=month * 30)

        await session.execute(update(User).where(User.user_id == user_id).values(subscription_end_date=new_subscription_end_date))
        await session.commit()



    async def get_subscription(self, session: AsyncSession, user_id):
        """ Получаем дату подписки юзера"""
        user = await session.execute(select(User.subscription_end_date).where(User.user_id == user_id))
        user_ =  user.scalar_one_or_none()

        return user_

class CategoryLevelDb :

    async def get_level(self, session: AsyncSession, level_name):
        async with session.begin() :
            level = await session.execute(select(Level.id).where(Level.level_name == level_name))
            level_ =  level.scalar_one_or_none()
            # print(f'{level} || Level')
            return level_
    
    async def get_level_name(self, session: AsyncSession, user_id):    
        query = select(Level.level_name).join(User, Level.id == User.level_id).filter(User.user_id == user_id)
        result = await session.execute(query)
        return result.scalar_one_or_none()

    async def get_categories(self, session: AsyncSession, level):
        async with session.begin() :
            categories_all = await session.execute(select(Category.name).where(Category.level_id == level))
            categories =  categories_all.scalars().all()
            # print(categories)

            return categories
    
    async def get_category(self, session: AsyncSession, category, level):
        # async with session.begin() :
        category = await session.execute(select(Category.id).where(Category.name == category).where(Category.level_id == level))
        category_ =  category.scalar_one_or_none()
        # print(f'{category} || Category')
        return category_

    async def set_level(self, session: AsyncSession, user_id, level_id):
        async with session.begin():
            stmt = (
                update(User).
                where(User.user_id == user_id).
                values(level_id=level_id)
            )
            await session.execute(stmt)
            await session.commit()
        
    async def set_category(self, session: AsyncSession, user_id, cat_name, level_id):
        # async with session.begin():
            # User.category_id
            # print(f'CAT NAME : {cat_name}')
        category_id = await self.get_category(session, cat_name, int(level_id))
        print(f'category_id : {category_id}, user_id : {user_id}, cat_name : {cat_name}, level_id : {level_id}')

        stmt = (
            update(User).
            where(User.user_id == int(user_id)).
            values(category_id=category_id)
        )
        await session.execute(stmt)
        await session.commit()
        return [True, category_id]
        
    async def get_category_user(self, session: AsyncSession, user_id):
        async with session.begin() :
            category = await session.execute(select(User.category_id).where(User.user_id == user_id))
            category_ =  category.scalar_one_or_none()
            return category_
    
    async def get_category_name(self, session: AsyncSession, user_id):
        query = select(Category.name).join(User, Category.id == User.category_id).filter(User.user_id == user_id)
        result = await session.execute(query)
        return result.scalar_one_or_none()

        


    async def update_hours(self, session: AsyncSession, user_id, hours):
        async with session.begin():
            stmt = (
                update(User).
                where(User.user_id == user_id).
                values(words_time=hours)
            )
            await session.execute(stmt)
            await session.commit()
        

class WordsDb :

    async def restart_words(self, session: AsyncSession, userid, category_id):
        # async with session.begin():
        words_ = await session.execute(select(Word.id).where(Word.category_id == category_id).order_by(Word.id))
        words = words_.scalars().all() # [2, 3]

        stmt = (
            update(LastWord).
            where(LastWord.user_id == userid, LastWord.category_id == category_id).
            values(word_id=words[0])
        )
        await session.execute(stmt)
        await session.commit()

    async def get_words_word(self, session: AsyncSession):
        result = await session.execute(select(Word.word))
        return result.scalars().all()

    async def get_words(self, session: AsyncSession):
        # async with session.begin():
        words_result = await session.execute(
            select(Word.word, Word.url_audio)
        )
        words = words_result.fetchall()

        # Create a dictionary to store the words and their URLs
        word_audio_dict = {}
        for word, audio_url in words:
            word_audio_dict[word] = audio_url

        return word_audio_dict
        

    async def save_urls_word(self, session: AsyncSession, word, audio_url):
        try:
            # async with session.begin():
            stmt = (
                update(Word).
                where(Word.word == word).
                values(url_audio=audio_url)
            )
            await session.execute(stmt)
            await session.commit()
        except Exception as e:
            logger.error(f'Error in save_urls_word: {e}')


    async def update_or_return_last_word(self, session: AsyncSession, user_id, word_id, category_id):
        """
        Help function for task: get next word id or None if at end of category
        """
        words = await redis_cache.get(f'words_{category_id}')
        if words is None:
            # Load from DB if not in cache
            words_ = await session.execute(select(Word.id).where(Word.category_id == category_id).order_by(Word.id))
            words = words_.scalars().all()
            if words:
                await redis_cache.set(f'words_{category_id}', words, 60*6)

        if not words:
            return None

        next_word_id = None
        for word in words:
            if word > int(word_id):
                next_word_id = word
                break

        return next_word_id if next_word_id else None

    async def set_last_word(self, session: AsyncSession, user_id, category_id):
        """
        Добавляем последнее слово юзера из определенной категории
        :: Получаем первое слово категории
        :: Если у юзера слова нет - добавляем его
        """
        # async with session.begin():
        word_ = await session.execute(
            select(Word.id, Word.word)
            .where(Word.category_id == category_id)
            .order_by(Word.id.asc()) )
        
        word_row = word_.first()

        if word_row is not None:
            word_id, word_name = word_row
            stmt = (
                insert(LastWord).
                values(user_id=user_id, category_id=category_id, word_id=word_id)
            )
            await session.execute(stmt)
            await session.commit()

            return word_name
            
    async def get_last_word(self, session: AsyncSession, user_id, cat_id):
        """
        Получаем последнее слово юзера по категории
        :: Получаем ластворд юзера по выбранной категории
        """
        # async with session.begin() :
        user_last_word = await session.execute(select(LastWord.word_id).where(LastWord.user_id == user_id, LastWord.category_id == cat_id))
        user_last_word_id = user_last_word.scalar_one_or_none()
        # print(f'user_last_word_id: {user_last_word_id}')
        return user_last_word_id


    async def update_last_word(self, bot, keyboard, session: AsyncSession, user_id, userid, word_id, category_id):
        """
        Обновляем последнее слово юзера из определенной категории
        :: Обновляем на следующеее слово
        """
        begin_ctx = session.begin_nested() if session.in_transaction() else session.begin()
        async with begin_ctx:

            words = await redis_cache.get(f'words_{category_id}')
            if words is None:
                words_ = await session.execute(select(Word.id).where(Word.category_id == category_id).order_by(Word.id))
                words = words_.scalars().all() # [2, 3]
                await redis_cache.set(f'words_{category_id}', words, 60*6)

            next_word_id = None
            for word in words:
                if word > int(word_id):
                    next_word_id = word
                    break

            if next_word_id:
                await session.execute(
                    update(LastWord).
                    where(LastWord.user_id == userid, LastWord.category_id == category_id).
                    values(word_id=next_word_id)
                )
                await session.commit()
            else:
                try:
                    _notif = await session.execute(select(Notifications).where(Notifications.category_id == category_id, Notifications.userid == userid))
                    if _notif.scalar_one_or_none() is None:
                        new_notif = Notifications(category_id=category_id, userid=userid)
                        session.add(new_notif)
                        await session.commit()
                        await bot.send_message(user_id, 'Вы получили все слова из категории. Вы можете выбрать новую категорию, либо повторить пройденные', reply_markup=await keyboard(userid, category_id, word_id))
                    else:
                        return
                except Exception as e:
                    logger.error(f'Error in update_last_word: {e}')

    async def get_next_word(self, session: AsyncSession, user_id, word_id, category_id):
        """
        Получаем следующее слово юзера из определенной категории
        """
        words = await redis_cache.get(f'words_{category_id}')
        if words is None:
            words_ = await session.execute(select(Word.id).where(Word.category_id == category_id).order_by(Word.id))
            words = words_.scalars().all() # [2, 3]
            await redis_cache.set(f'words_{category_id}', words, 60*6)

        next_word_id = None
        for word in words:
            if word > int(word_id):
                next_word_id = word
                # print(f'next_word_id : {next_word_id}')
                break

        if next_word_id:
            # print(f'next_word_id : {next_word_id}')
            # async with session.begin():
            await session.execute(
                update(LastWord).
                where(LastWord.user_id == user_id, LastWord.category_id == category_id).
                values(word_id=next_word_id)
            )
            await session.commit()

            res= await session.execute(
                select(Word.word).where(Word.id == next_word_id, Word.category_id == category_id)
            )
            result = res.scalar_one_or_none()
            return result
        else:
            return False
    
    async def get_word_meta(self, session: AsyncSession, word_id: int, category_id: int):
        res = await session.execute(
            select(Word.word, Word.sentence, Word.translation).where(
                Word.id == int(word_id),
                Word.category_id == int(category_id),
            )
        )
        row = res.first()
        return row

    async def get_profile(self, session: AsyncSession, user_id):
        query = select(
            Level.level_name,
            Category.name,
            User.subscription_end_date
        ).join(User, Level.id == User.level_id).join(Category, Category.id == User.category_id).filter(User.user_id == user_id)

        # Выполняем запрос
        result = await session.execute(query)
        user_data = result.fetchone()
        return user_data

class DealsDb :

    async def get_access_deals(self, session: AsyncSession):
        async with session.begin() :
            access_deals_ = await session.execute(select(func.sum(Deal.deal)).where(Deal.is_access == True))
            access_deals =  access_deals_.scalar_one_or_none()
            return access_deals
        
    async def get_last_access_deals(self, session: AsyncSession): 
        async with session.begin() : 
            deals_month = await session.execute(select(func.sum(Deal.deal)).where(Deal.created_at >= datetime.now() - timedelta(days=30)).where(Deal.is_access == True))
            deals_week = await session.execute(select(func.sum(Deal.deal)).where(Deal.created_at >= datetime.now() - timedelta(days=7)).where(Deal.is_access == True)) 
            deals_day = await session.execute(select(func.sum(Deal.deal)).where(Deal.created_at >= datetime.now() - timedelta(days=1)).where(Deal.is_access == True)) 
            return {'month': deals_month.scalar_one(), 'week': deals_week.scalar_one(), 'day': deals_day.scalar_one()} 


    async def create_deal(self, session: AsyncSession, deal, type_pay, unique_id, user_id):
        # async with session.begin() :
        stmt = (
            insert(Deal).
            values(deal=deal, is_access=False, type_pay=type_pay, unique_id=unique_id, user_id=user_id)
        )
        await session.execute(stmt)
        await session.commit()

    async def update_deal(self, session: AsyncSession, unique_id):
        # async with session.begin() :
        stmt = (
            update(Deal).where(Deal.unique_id == unique_id).
            values(is_access=True)
        )
        await session.execute(stmt)
        await session.commit()


class TextDB:

    async def get_text(self, name, session: AsyncSession):
        """
        Получаем текст либо из редиса или бд
        """
        try:
            text = await redis_cache.get(name)
            if text is None:
                text_ = await session.execute(select(Text.text).where(Text.name == name))
                text = text_.scalar_one_or_none()
                await redis_cache.set(name, text, 60*60*60)
                return text
            return text
        except Exception as e:
            print(e)

    async def set_text(self, name, text, session: AsyncSession):
        """
        Сохраняем текст в редисе и бд
        """
        await redis_cache.set(name, text, 60*60*60)
        await session.execute(insert(Text).values(name=name, text=text))
        await session.commit() 
    
    async def update_text(self, name, text, session: AsyncSession):
        """
        Обновляем текст 
        """
        await redis_cache.set(name, text, 60*60*60)
        await session.execute(update(Text).where(Text.name == name).values(text=text))
        await session.commit()

    async def refresh_text(self, name):
        """
        Обновляем текст 
        """
        text = await self.get_text(name)
        await redis_cache.set(name, text, 60*60*60)


class RefDB:

    async def add_ref(self, session: AsyncSession, user_id: int,username, referrer_id: int):
        async with session.begin():
            user__ = await session.execute(select(Referral).where(Referral.user_id == user_id))
            user = user__.scalar_one_or_none()
            if user is None:
                new_ref = Referral(user_id=user_id, username=username, referrer_id=referrer_id)
                await session.merge(new_ref)
                await session.commit()
            else:
                return 'no'

    async def get_count_referrals(self, session: AsyncSession, user_id: int):
        count_ = await session.execute(select(func.count(Referral.user_id)).where(Referral.referrer_id == user_id))
        res =  count_.scalar_one_or_none()
        if res is None:
            return 0
        return res

class NotificationDB:

    async def get_notification(self, session: AsyncSession, user_id: int, cat_id : int):
        # async with session.begin() :
        notification = await session.execute(select(Notifications).where(Notifications.userid == user_id,  Notifications.category_id == cat_id))
        notification_ =  notification.scalar_one_or_none()
        return notification_

    async def delete_notification(self, session : AsyncSession, user_id : int, cat_id : int):
        _notif = await self.get_notification(session, user_id, cat_id)
        if _notif is not None:
            await session.execute(delete(Notifications).where(Notifications.userid == user_id,  Notifications.category_id == cat_id))
            await session.commit()
            return True
        

class Database(UserDB, CategoryLevelDb, WordsDb, 
               DealsDb, TextDB, RefDB, NotificationDB) :
    pass


database = Database()