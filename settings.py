from dotenv import load_dotenv
import os
from hashlib import sha256
import random as r


load_dotenv()

def a(b):
    c = str(b)
    d = r.randint(1, 10)
    e = ''
    for f in c:
        g = str((int(f) + d) % 10)
        e += g
    return f"{d}{e}"

def h(i):
    j = int(i[0])
    k = i[1:]
    l = ''
    for m in k:
        n = str((int(m) - j) % 10)
        l += n
    return int(l)





class Settings :
    def __init__(self):
        self.YOO_TOKEN = os.getenv('YOO_TOKEN')
        self.YOO_IDENTIFIER = os.getenv('YOO_IDENTIFIER')

        self.CRYPTOBOT_TOKEN = os.getenv('CRYPTOBOT_TOKEN')

        self.BOT_TOKEN = os.getenv('BOT_TOKEN')

        self.PRICES_SUBS = [ int(os.getenv('PRICE_MONTH')),
                             int(os.getenv('PRICE_6_MONTH')),
                             int(os.getenv('PRICE_12_MONTH'))   ]
        
        self.REDIS_HOST = os.getenv('REDIS_HOST')
        self.REDIS_PORT = int(os.getenv('REDIS_PORT'))
        self.REDIS_EXPIRE = int(os.getenv('REDIS_EXPIRE'))

        self.DATABASE_USER = os.getenv('DATABASE_USER')
        self.DATABASE_PASSWORD = os.getenv('DATABASE_PASSWORD')
        self.DATABASE_HOST = os.getenv('DATABASE_HOST')
        self.DATABASE_PORT = int(os.getenv('DATABASE_PORT'))
        self.DATABASE_NAME = os.getenv('DATABASE_USERNAME')

        self.ADMINS = [3788726441, 95229946036]

        self.TIME_CARD = 10
        self.TIME_CRYPTO = 60
        self.AWAIT_PAY = 25
        self.TIME_UPDATE_COUNT_USERS = 120
        self.RATE_LIMITER = 3

        self.KEY_CURRENCY = '5cbbd8a0699cf74397711c120be307c483071debb7ebe9e4e048528dd6d18b5a'


    def __repr__(self):
        pass

menu_puy_test_text = lambda x : f"""
Выбери план

1 месяц — 290₽
6 месяцев —  <s>1740₽</s>  990₽ (выгода 750₽)
1 год — <s>3480₽</s>  1990₽ (выгода 1490₽)

Либо получи месяц бесплатно, если по твоей ссылке перейдет 10 человек»

Просто перешли эту ссылку 10 друзьям {x}, которые хотят выучить новые слова. Как только они перейдут по ней, ты получишь подписку на 1 месяц бесплатно ✅

Бесплатно по-английски это “free”.
Бесплатный и свободный — 🆓
"""

api_key_list = [
    "KMzCM8qIZ6ubTlRGZroxV2bDNkfRyYC4zkifte380dk",
    "7eBAgdwOSKTyWHjO0UL2YNqVzgfF-o3j_JR1EWa0lPI",
    "r3psADmogd_VmtVQuLof7zIjuxLz0Py9GTbnQllWnP0"
]

settings = Settings()