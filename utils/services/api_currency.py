import aiohttp


class ApiCurrency :

    def __init__(self):
        self.headers =  {'Apikey' : '5cbbd8a0699cf74397711c120be307c483071debb7ebe9e4e048528dd6d18b5a'}
        self.params = {'fsym' : 'USDT', 'tsyms' : 'USD,RUB'}
        self.url = 'https://min-api.cryptocompare.com/data/price'

    async def get_usdt_rate(self):
        async with aiohttp.ClientSession() as session:
            response = await session.get(url=self.url, headers=self.headers, params=self.params)
            response = await response.json()
            return response['RUB']

    async def get_rubles_forusdt(self, rubles, usdt):
        usdt_rate = usdt
        new = int(rubles) / usdt_rate
        return f'{float(new):.2f}'
    

    async def get_usdt_cache(self, redis, summa):
        cache = await redis.get('usdt')
        if cache is not None:
            return cache
        else:
            summa = await self.get_usdt_rate()
            await redis.set('usdt', summa, 3600)
            return summa
            



api_currency = ApiCurrency()