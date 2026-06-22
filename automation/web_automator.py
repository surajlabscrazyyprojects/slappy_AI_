import asyncio
import logging
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

logger = logging.getLogger("NeoAssistant")

class WebAutomator:
    def __init__(self):
        self.playwright = None
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.page: Page = None
        self._is_initialized = False

    async def start(self):
        if self._is_initialized:
            return
        logger.info("Initializing Playwright...")
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            channel="chrome",  
            headless=True, 
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
        )
        self.context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        self._is_initialized = True
        logger.info("Playwright ready.")

    async def stop(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        self._is_initialized = False

    async def search_youtube(self, query: str) -> str:
        if not self._is_initialized:
            await self.start()
        self.page = await self.context.new_page()
        try:
            url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            await self.page.goto(url, wait_until="networkidle")
            selectors = ["ytd-video-renderer #video-title", "a#video-title", "h3 a"]
            title = "No results found"
            for selector in selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        title = await element.inner_text()
                        break
                except Exception:
                    continue
            await self.page.close()
            return title.strip()
        except Exception as e:
            logger.error(f"YouTube scrape failed: {e}")
            if self.page:
                await self.page.close()
            return "Error fetching YouTube results."

    async def get_wikipedia_summary(self, topic: str) -> str:
        if not self._is_initialized:
            await self.start()
        self.page = await self.context.new_page()
        try:
            url = f"https://en.wikipedia.org/wiki/{topic.replace(' ', '_')}"
            await self.page.goto(url, wait_until="networkidle")
            paragraph = await self.page.eval_on_selector("p", "el => el.textContent")
            await self.page.close()
            return paragraph.strip()
        except Exception as e:
            logger.error(f"Wikipedia scrape failed: {e}")
            if self.page:
                await self.page.close()
            return "Could not find Wikipedia summary."
