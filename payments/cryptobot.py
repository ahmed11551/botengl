from aiocryptopay import AioCryptoPay, Networks

from settings import settings


class CryptoBot():
    def __init__(self) -> None:
        self.crypto = AioCryptoPay(token=settings.CRYPTOBOT_TOKEN, network=Networks.MAIN_NET)
    

    async def create_payment(self, amount, asset='USDT'):
        payment =  await self.crypto.create_invoice(asset=asset, amount=amount)

        return [ payment.invoice_id, payment.bot_invoice_url ]

    async def check_payment_status(self, rand_hash):
        invoices = await self.crypto.get_invoices(invoice_ids=rand_hash)
        if invoices and len(invoices) > 0:
            return invoices[0].status == 'paid'
        return False
    
    async def delete_payment(self, rand_hash):
        await self.crypto.delete_invoice(rand_hash)
        return 'Payment deleted'


cryptobot = CryptoBot()