import aiohttp

# from utils import WorkerService
# from .workers import WorkerService

class VideoWorker:
    """
    Класс для работы с сервисом видео
    
    funcs: Скачивает видео по заданному тексту
    """
    def __init__(self):
        self.url = 'https://www.playphrase.me/api/v1/phrases/search'
        self.params = {
            'q': None,
            'limit': 10,
            'language': 'en',
            'platform': 'desktop safari',
            'skip': 0
        }
        self.headers = {
            'Cookie': '_gid=GA1.2.1574773155.1727735470; _ga=GA1.1.547854120.1727735470; _ga_372XH40KE2=GS1.1.1727735470.1.0.1727735707.0.0.0; ring-session=8042e9f0-5255-45a4-ac98-9e7f306d2ed8; _ga_Z39GDS21LF=GS1.1.1727735469.1.1.1727736014.0.0.0',
            'Sec-Ch-Ua': '"Not;A=Brand";v="24", "Chromium";v="128"',
            'X-Csrf-Token': 'cmf6ALYjeK3Xxi1Wobc1dIitdPqz+IjROylUqKHePZ+HQCkfROzIedaKmgSWlbgJogBBpd5HpkcmvFLF',
            'Accept-Language': 'ru-RU,ru;q=0.9',
            'Sec-Ch-Ua-Mobile': '?0',
            'Authorization': 'Token',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.6613.120 Safari/537.36',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Dest': 'empty',
            'Referer': 'https://www.playphrase.me/',
            'Accept-Encoding': 'gzip, deflate, br',
            'Priority': 'u=1, i'
        }

    async def tts_request(self, text):
        """
        Получаем url всех видео по заданному тексту 
        """
        self.params['q'] = text
        async with aiohttp.ClientSession() as session:
            async with session.get(self.url, headers=self.headers, params=self.params) as response:
                if response.status == 200:
                    data = await response.json()
                    video_urls = [phrase['video-url'] for phrase in data['phrases']]
                    return video_urls
                    # print(video_urls)
                else:
                    print(f"Ошибка при запросе: {response.status}, {await response.text()}")
    
    async def __download(self, video_url, text):
        async with aiohttp.ClientSession() as session:
            async with session.get(video_url) as response:
                if response.status == 200:
                    with open(f'media/{text}.mp4', 'wb') as f:
                        f.write(await response.read())
                    print("Видео успешно скачано!")
                else:
                    print(f"Ошибка при скачивании видео: {response.status}")


    async def download(self, text):
        self.params['q'] = text
        video_url = await self.tts_request(text)
        if video_url:
            await self.__download(video_url[1], text)


    async def get_url(self, text):
        video_url = await self.tts_request(text)
        return video_url[0]
# Usage

video_worker = VideoWorker()
