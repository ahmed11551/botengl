from urllib.parse import quote


class SelectelS3:
    """
    Класс для работы с облаком Selectel S3
    """
    def __init__(self):
        self.url = 'https://002bd233-0df4-4df9-8923-006394bdfdce.selstorage.ru'
        self.quiz_url = 'https://41ce9b94-f42e-49e9-8cd4-e3d33fdef1ff.selstorage.ru'

    async def get_audio_url(self, word):
        """
        Получает ссылку на аудиофайл по слову
        """
        word_with_spaces_replaced = quote(word)
        return f'{self.url}/{word_with_spaces_replaced}.mp3'
    
    async def get_image_url(self, name):
        """
        Получаем ссылку на картинку
        """
        word_with_spaces_replaced = quote(name)
        return f'{self.quiz_url}/{word_with_spaces_replaced}.jpg'


selectel_s3 = SelectelS3()