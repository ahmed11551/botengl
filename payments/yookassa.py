from yookassa import Configuration
from yookassa import Payment
import uuid
import base64
from settings import settings
import aiohttp


class Yookassa:
    def __init__(self):
        self.create_payment_url = 'https://api.yookassa.ru/v3/payments'
        Configuration.configure(settings.YOO_IDENTIFIER, settings.YOO_TOKEN)

    async def create_payment(self, amount, currency='RUB', description='Payment description', payment_method='sberbank'):
        headers = {
            "Idempotence-Key": str(uuid.uuid4()),
            "Content-Type": "application/json",
            "Authorization": f"Basic {self.get_auth_token()}"
        }

        data = {
            "amount": {
                "value": f'{float(amount):.2f}',
                "currency": 'RUB',
            },
            "payment_method_data": {
                "type": payment_method
            },
            "confirmation": {
                "type": "redirect",
                "return_url": "https://t.me/Words3bot"
            },
            'receipt' : {
                "email": "john.doe@example.com",
                "phone": "+71234567890",
                "items": [
                    {
                        "amount": {'value': f'{float(amount):.2f}', 'currency': 'RUB'},
                        "description" : 'Product',
                        "vat_code" : 2,
                        "payment_subject" : 'payment',
                        "payment_mode": 'full_payment',
                        "quantity": 1,
                        "tax": 0
                    } ] },
            "capture": True,
            "description": description
        
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(self.create_payment_url, headers=headers, json=data) as response:
                try :
                    response_data = await response.json()
                    payment_id = response_data['id']
                    link = response_data['confirmation']['confirmation_url']
                    return [payment_id, link]
                except Exception as ex:
                    print(f"Error creating payment: {response.status}, {await response.text()}")
                    return None

    async def check_payment_status(self, payment_id):
        payment = Payment.find_one(payment_id)
        # print(f'Checking payment status: {payment.status}')
        # if payment.status == 'succeeded' or  payment.status == 'waiting_for_capture':
        if payment.status == 'succeeded':
            return True
        else:
            return False
    # @staticmethod
    def get_auth_token(self):
        return base64.b64encode(f"{settings.YOO_IDENTIFIER}:{settings.YOO_TOKEN}".encode()).decode()


yookassa = Yookassa()