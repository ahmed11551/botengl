from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    BigInteger,
    VARCHAR,
    BOOLEAN,
    FLOAT,
    UniqueConstraint,
    ARRAY,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .engine import BaseModel


class User(BaseModel):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(VARCHAR(255), nullable=True)
    user_id = Column(BigInteger, unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    subscription_end_date = Column(DateTime(timezone=True), nullable=True)
    words_time = Column(
        Integer, nullable=True
    )  # Промежуток получения слов. Варианты : 6, 3, 2

    # Связываем пользователя с уровнем
    level_id = Column(Integer, ForeignKey("levels.id"))
    level = relationship("Level", back_populates="users", lazy='joined')

    # Связываем пользователя с категорий
    category_id = Column(Integer, ForeignKey("categories.id"))
    category = relationship("Category", back_populates="users", lazy='joined')

    get_gift = Column(BOOLEAN, nullable=True)

    deals = relationship("Deal", back_populates="user")


class Level(BaseModel):
    __tablename__ = "levels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    level_name = Column(VARCHAR(255), nullable=False)  # уровень юзера

    # Связываем уровень с пользователями (один уровень может принадлежать многим пользователям)
    users = relationship("User", back_populates="level")

    # Связываем уровень с категориями (один уровень может иметь много категорий)
    categories = relationship("Category", back_populates="level")

    # Связываем уровень с словами (один уровень может иметь много слов)
    words = relationship("Word", back_populates="level")

    # Связываем уровень с темами (один уровень может иметь много тем)
    topics = relationship("Topic", back_populates="level")


class Category(BaseModel):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    level_id = Column(Integer, ForeignKey("levels.id"))  # Уровень категории
    name = Column(VARCHAR(255), nullable=False)  # название категории

    # Связываем категорию с уровнем (много категорий к одному уровню)
    level = relationship("Level", back_populates="categories")

    # Связываем категорию с пользователями (много пользователей в одной категории)
    users = relationship("User", back_populates="category")

    # Связываем категорию со словами
    words = relationship("Word", back_populates="category")


class Word(BaseModel):
    __tablename__ = "words"

    id = Column(Integer, primary_key=True, autoincrement=True)
    word = Column(VARCHAR(255), nullable=False)  # само слово
    sentence = Column(VARCHAR(500), nullable=False)  # предложение с этим словом
    translation = Column(VARCHAR(500), nullable=True)  # перевод
    url_audio = Column(VARCHAR(300), nullable=True)  # ссылка на аудио
    url_video = Column(VARCHAR(300), nullable=True)  # ссылка на видео
    level_id = Column(Integer, ForeignKey("levels.id"))
    category_id = Column(Integer, ForeignKey("categories.id"))

    # Связываем слово с категорией
    category = relationship("Category", back_populates="words")
    level = relationship("Level", back_populates="words")


class LastWord(BaseModel):
    __tablename__ = "last_words"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    category_id = Column(Integer, ForeignKey("categories.id"))
    word_id = Column(Integer, ForeignKey("words.id"))

    __table_args__ = (UniqueConstraint("user_id", "category_id", name="uix_lastword_user_category"),)


class Deal(BaseModel):
    __tablename__ = "analytics"

    id = Column(Integer, primary_key=True, autoincrement=True)  # ID autoincrement
    deal = Column(FLOAT)  # Сумма сделки
    is_access = Column(BOOLEAN, nullable=False)  # Успешность сделки - True or False
    created_at = Column(
        DateTime(timezone=True), server_default=func.now()
    )  # Дата создания сделки
    type_pay = Column(
        VARCHAR(255)
    )  # Тип сделки : [ Cryptobot, Wallet, SberPay, Bank_Card ]
    unique_id = Column(VARCHAR(255))  # [ Уникальный ид сделки]
    user_id = Column(Integer, ForeignKey("users.id"))  # user_id ( users.id )

    user = relationship("User", back_populates="deals")  # Связываем сделку с юзером


class Text(BaseModel):
    __tablename__ = "texts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(VARCHAR(255), nullable=False)
    text = Column(VARCHAR(5000), nullable=False)


class Referral(BaseModel):
    __tablename__ = "referrals"

    id = Column(Integer, primary_key=True)
    referrer_id = Column(BigInteger)
    username = Column(VARCHAR(32))
    user_id = Column(BigInteger)


class Notifications(BaseModel):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer)
    userid = Column(Integer)

    __table_args__ = (UniqueConstraint("userid", "category_id", name="uix_notifications_user_category"),)


class LearnWord(BaseModel):
    __tablename__ = "learn_words"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    word_id = Column(Integer, ForeignKey("words.id"))

    __table_args__ = (UniqueConstraint("user_id", "word_id", name="uix_user_word"),)


class Topic(BaseModel):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    level_id = Column(Integer, ForeignKey("levels.id"))
    name = Column(String)
    theory = Column(String)
    url_audio = Column(VARCHAR(300), nullable=True)  # ссылка на аудио
    url_video = Column(VARCHAR(300), nullable=True)  # ссылка на видео

    level = relationship("Level", back_populates="topics")
    tests = relationship("Test", back_populates="topic")


class Ask(BaseModel):
    __tablename__ = "asks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    test_id = Column(Integer, ForeignKey("tests.id"))
    question = Column(String)
    correct_answer = Column(String)
    options = Column(ARRAY(String))

    test = relationship("Test", back_populates="asks")


class Test(BaseModel):
    __tablename__ = "tests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    topic_id = Column(Integer, ForeignKey("topics.id"))

    topic = relationship("Topic", back_populates="tests")
    user_completed_tests = relationship("UserCompletedTest", back_populates="test")
    asks = relationship("Ask", back_populates="test")


class UserCompletedTest(BaseModel):
    __tablename__ = "user_completed_tests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    test_id = Column(Integer, ForeignKey("tests.id"))

    test = relationship("Test", back_populates="user_completed_tests")

    __table_args__ = (UniqueConstraint("user_id", "test_id", name="uix_user_test"),)
