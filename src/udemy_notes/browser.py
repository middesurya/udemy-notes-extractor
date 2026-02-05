"""Playwright browser client with Udemy authentication."""
import json
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from rich.console import Console

from .config import Settings

console = Console()

class UdemyBrowser:
    LOGIN_URL = "https://www.udemy.com/join/login-popup/"
    HOME_URL = "https://www.udemy.com/"

    def __init__(self, settings: Settings):
        self.settings = settings
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    async def start(self) -> None:
        """Start browser with stealth settings."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.settings.headless,
            slow_mo=self.settings.slow_mo,
        )
        self._context = await self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        # Anti-detection
        await self._context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        """)
        self._page = await self._context.new_page()

    async def close(self) -> None:
        """Close browser."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    @property
    def page(self) -> Page:
        if not self._page:
            raise RuntimeError("Browser not started")
        return self._page

    async def load_cookies(self) -> bool:
        """Load saved cookies."""
        if not self.settings.cookies_path.exists():
            return False
        cookies = json.loads(self.settings.cookies_path.read_text())
        await self._context.add_cookies(cookies)
        return True

    async def save_cookies(self) -> None:
        """Save current cookies."""
        cookies = await self._context.cookies()
        self.settings.cookies_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings.cookies_path.write_text(json.dumps(cookies, indent=2))

    async def is_logged_in(self) -> bool:
        """Check if logged into Udemy."""
        await self.page.goto(self.HOME_URL)
        try:
            await self.page.wait_for_selector('[data-purpose="user-dropdown"]', timeout=5000)
            return True
        except:
            return False

    async def login_interactive(self) -> bool:
        """Interactive login - opens browser for user to login."""
        console.print("[yellow]Opening browser for Udemy login...[/yellow]")
        console.print("[yellow]Please log in manually, then press Enter here when done.[/yellow]")

        await self.page.goto(self.LOGIN_URL)
        input("Press Enter after logging in...")

        if await self.is_logged_in():
            await self.save_cookies()
            console.print("[green]Login successful! Cookies saved.[/green]")
            return True
        console.print("[red]Login failed. Please try again.[/red]")
        return False
