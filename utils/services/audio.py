from fake_useragent import UserAgent

import aiohttp

# from utils import WorkerService
from .workers import WorkerService


class AudioWorker(WorkerService):

    def __init__(self) -> None:
        pass

    async def tts_request(self, text):
        url = 'https://apihost.ru/tts.php'
        ua = UserAgent()
        headers = {
            'User-Agent': ua.random,
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'X-Requested-With': 'XMLHttpRequest',
            'Origin': 'https://apihost.ru',
            'Referer': 'https://apihost.ru/voice',
            'Connection': 'keep-alive'
        }

        data = {
            "data": [{
                "lang": "ru-RU",
                "speaker": "3",
                "emotion": "neutral",
                "text": text,
                "rate": "1.0",
                "pitch": "1.0",
                "type": "wav",
                "pause": "0"
            }]
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=data) as response:
                if response.status == 200:
                    json_response = await response.json()
                    if json_response.get("status") == 200:
                        audio_url = json_response.get("audio")
                        return audio_url
                    else:
                        print("Ошибка в статусе ответа:", json_response)
                else:
                    print("Ошибка в запросе:", response.status)

        return None

    async def __download(self, audio_url, text):
        print(f'AUDIO_URL : {audio_url}')
        async with aiohttp.ClientSession() as session:
            async with session.get(audio_url) as audio_response:
                if audio_response.status == 200:
                    with open(f'media/audio/{text}.wav', 'wb') as f:
                        f.write(await audio_response.read())
                    print("Аудиофайл успешно скачен!")
                else:
                    print("Ошибка при скачивании аудиофайла:", audio_response.status)

    async def download(self, text):

        text_to_convert = text 
        audio_url = await self.tts_request(text_to_convert)
        if audio_url:
            await self.__download(audio_url, text)

    async def get_url(self, text):
        text_to_convert = text
        audio_url = await self.tts_request(text_to_convert)
        return audio_url



audio_worker = AudioWorker()
