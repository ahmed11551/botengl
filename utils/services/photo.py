from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
import re
import httpx
import asyncio
from typing import Optional, List, Sequence, Dict, Any
from .workers import WorkerService
from utils.logger import get_logger
from selenium.common.exceptions import TimeoutException

__doc__ = """
    Модуль для работы с unsplash.com
    Парсит фотографии с сайта unsplash.com
"""


class UnplashParser(WorkerService):
    def __init__(self):
        # import chromedriver_binary

        self.options = webdriver.ChromeOptions()
        self.options.add_argument("--no-sandbox")
        self.options.add_argument("--headless")
        self.options.add_argument("--disable-dev-shm-usage")

        self.driver = webdriver.Chrome(options=self.options)

        self.url = 'https://unsplash.com/s/photos/'
    
    async def get_url(self, text):
        try:
            self.driver.get("https://unsplash.com/s/photos/" + text)
            html = self.driver.page_source 
            soup = BeautifulSoup(html, 'html.parser')
            photos = soup.find_all('img')
            for photo in photos:
                # получаем где srcset начинается с https://images.unsplash.com/ и не оканчивается на h=32
                # если это так, печатаем адрес фотографии
                if photo['src'].startswith('https://images.unsplash.com/') and not photo['src'].endswith('h=32'):
                    url = photo['src']
                    return url
                else:
                    continue
        
        except Exception as e:
            return 'Invalid'

    async def quit_driver(self):
        self.driver.quit()


class PexelsParser(WorkerService):
    """
    Парсер изображений с pexels.com по поисковому запросу.
    Используем Selenium, т.к. сайт подгружает контент динамически.
    """

    def __init__(self) -> None:
        # локаль ru-ru, как указано в ТЗ
        self.base_url = "https://www.pexels.com/search/"
        self._img_pattern = re.compile(r"^https://images\\.pexels\\.com/")
        self.logger = get_logger(__name__)

        options = webdriver.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--headless=new")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-software-rasterizer")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-sync")
        options.add_argument("--disable-default-apps")
        options.add_argument("--disable-preconnect")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--disable-background-networking")
        options.add_argument("--disable-client-side-phishing-detection")
        options.add_argument("--disable-hang-monitor")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-prompt-on-repost")
        options.add_argument("--disable-web-resources")
        options.add_argument("--enable-automation")
        options.add_argument("--no-service-autorun")
        options.add_argument("--password-store=basic")
        options.add_argument("--use-mock-keychain")
        options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        )
        options.add_argument("--lang=ru-RU")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--dns-server=8.8.8.8")
        options.add_argument("--disable-features=VizDisplayCompositor")
        options.add_argument("--enable-features=NetworkService,NetworkServiceInProcess")
        options.add_argument("--ozone-platform=headless")
        options.add_argument("--use-angle=swiftshader-webgl")

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.set_page_load_timeout(30)

    async def get_url(self, text: str) -> str:
        query = quote_plus(text)
        url = f"{self.base_url}{query}/"

        try:
            self.logger.info(f"Loading URL: {url}")
            self.driver.get(url)
            
            self.logger.info("Waiting for page load...")
            WebDriverWait(self.driver, 30).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            self.logger.info("Page loaded successfully")
            
            img_selector = "img[src*='pexels.com']"
            try:
                self.logger.info(f"Waiting for pexels images with selector: {img_selector}")
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, img_selector))
                )
                self.logger.info("Pexels images found!")
            except TimeoutException:
                self.logger.warning("Timeout waiting for pexels images, continuing anyway...")
            
            for step in range(5):
                await asyncio.sleep(0.5)
                page_source = self.driver.page_source
                self.logger.info(f"Step {step}: Page source length = {len(page_source)}")
                
                soup = BeautifulSoup(page_source, "html.parser")
                
                all_imgs = soup.find_all("img", limit=50)
                self.logger.info(f"Step {step}: Found {len(all_imgs)} img tags")
                
                for i, img in enumerate(all_imgs[:10]):
                    src = img.get("src") or img.get("data-src") or ""
                    if src and "pexels" in src.lower():
                        self.logger.info(f"Found pexels image at step {step}, img {i}: {src[:80]}")
                        return src
                
                if step < 4:
                    self.driver.execute_script(
                        f"window.scrollTo(0, document.body.scrollHeight * {(step + 1)/6});"
                    )
            
            self.logger.warning(f"PexelsParser: images not found for query='{text}' after scrolls")
        except Exception as e:
            self.logger.exception(f"PexelsParser error for query='{text}': {e}")
        return "Invalid"

    async def quit_driver(self):
        try:
            self.driver.quit()
        except Exception:
            pass


async def get_photo_size(url: str) -> Optional[int]:
    """
    Возвращает Content-Length (байты) по URL фотографии, если доступен.
    """
    if not url or url == "Invalid":
        return None
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.head(url)
            resp.raise_for_status()
            length = resp.headers.get("Content-Length")
            return int(length) if length is not None else None
    except Exception:
        return None


class UnsplashApiClient:
    def __init__(
        self,
        api_keys: Sequence[str],
        base_url: str = "https://api.unsplash.com",
        timeout_seconds: float = 15.0,
    ) -> None:
        self._api_keys = [key for key in api_keys if key]
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout_seconds)
        self.logger = get_logger(__name__)

    async def get_url(self, text: str) -> str:
        if not text:
            self.logger.info("UnsplashApiClient: empty query")
            return "Invalid"
        if not self._api_keys:
            self.logger.error("UnsplashApiClient: api_key_list is empty")
            return "Invalid"

        params: Dict[str, Any] = {
            "query": text,
            "page": 1,
            "per_page": 1,
            "order_by": "relevant",
        }

        for key_index, key in enumerate(self._api_keys):
            headers = {"Authorization": f"Client-ID {key}"}
            try:
                self.logger.info(
                    f"Unsplash request | query={text} | key_index={key_index} | endpoint=/search/photos"
                )
                resp = await self._client.get("/search/photos", params=params, headers=headers)
                self.logger.info(
                    "Unsplash response | "
                    f"query={text} | key_index={key_index} | status={resp.status_code} | "
                    f"rate_limit={resp.headers.get('X-Ratelimit-Limit')} | "
                    f"rate_remaining={resp.headers.get('X-Ratelimit-Remaining')}"
                )
                resp.raise_for_status()

                data = resp.json()
                results = data.get("results") if isinstance(data, dict) else None
                if not results:
                    self.logger.info(f"Unsplash empty results | query={text}")
                    return "Invalid"

                first = results[0] if isinstance(results, list) else None
                if not isinstance(first, dict):
                    self.logger.error(f"Unsplash invalid payload | query={text}")
                    return "Invalid"

                urls = first.get("urls")
                if not isinstance(urls, dict):
                    self.logger.error(f"Unsplash invalid urls field | query={text}")
                    return "Invalid"

                url = urls.get("regular") or urls.get("small") or urls.get("thumb")
                if not url:
                    self.logger.info(f"Unsplash url missing | query={text}")
                    return "Invalid"

                self.logger.info(f"Unsplash selected url | query={text} | url={url}")
                return str(url)
            except Exception as e:
                self.logger.error(
                    f"Unsplash request failed | query={text} | key_index={key_index} | error={e}"
                )
                continue

        return "Invalid"

    async def aclose(self) -> None:
        await self._client.aclose()
