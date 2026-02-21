from payments import cryptobot, yookassa
from random import randint

async def create_payment(amount, desc, payment_method, method_2=None):
    if payment_method == 'yookassa':
        res = {'yookassa': {
            'generate_link': await yookassa.create_payment(amount, 'RUB', 'Оплата подписки в Words Bot', method_2),
            'payment_method': 'yookassa'
        } },
    if payment_method == 'crypto':
        if method_2 == 'cryptowallet':
            res = {'cryptowallet': {
                'generate_link': ...,
                'payment_method': 'cryptowallet'
            } },
        elif method_2 == 'cryptobot':
            res = {'cryptobot': {
                'generate_link': await cryptobot.create_payment(amount),
                'payment_method': 'cryptobot'
            } }

    return res



async def check_status_payment(pay_hash, payment_method):
    if payment_method == 'yookassa':
        res = {'yookassa': {
            'status': await yookassa.check_payment_status(pay_hash),
            'payment_method': 'yookassa'
        } },
    if payment_method == 'wallet':
        res = {'wallet': {
            'status': ...,
            'payment_method': 'wallet'
        } },
    if payment_method == 'cryptobot':
        res = {'cryptobot': {
            'status': await cryptobot.check_payment_status(pay_hash),
            'payment_method': 'cryptobot'
        } }

    return res



async def create_pay_hash(redis, pay_hash):
    for i in range(3):
        new_hash = randint(1, 9999)
        if await redis.get(new_hash) is None:
            await redis.set(new_hash, pay_hash, 1200)
            break
        else:
            continue
    return new_hash
        

async def get_cipher_hash(redis, pay_hash):
    return await redis.get(pay_hash)
