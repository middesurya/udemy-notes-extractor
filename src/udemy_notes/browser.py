"""Playwright browser client with Udemy authentication via CDP."""
import json
import asyncio
import subprocess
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
        self._chrome_proc = None

    async def start(self) -> None:
        """Start browser via CDP (Chrome DevTools Protocol)."""
        chrome_path = self._find_chrome()
        cdp_profile = str(Path.home() / ".udemy_notes" / "cdp_profile")
        Path(cdp_profile).mkdir(parents=True, exist_ok=True)

        self._chrome_proc = subprocess.Popen(
            [
                chrome_path,
                "--remote-debugging-port=9222",
                f"--user-data-dir={cdp_profile}",
                "--no-first-run",
                "--disable-blink-features=AutomationControlled",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        await asyncio.sleep(3)

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.connect_over_cdp(
            "http://localhost:9222"
        )
        self._context = self._browser.contexts[0]
        self._page = (
            self._context.pages[0]
            if self._context.pages
            else await self._context.new_page()
        )

    async def close(self) -> None:
        """Close browser and Chrome process."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        if self._chrome_proc:
            self._chrome_proc.terminate()
            self._chrome_proc = None

    @property
    def page(self) -> Page:
        if not self._page:
            raise RuntimeError("Browser not started")
        return self._page

    @property
    def context(self) -> BrowserContext:
        if not self._context:
            raise RuntimeError("Browser not started")
        return self._context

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
        await self.page.goto(self.HOME_URL, wait_until="domcontentloaded")
        await asyncio.sleep(3)
        try:
            await self.page.wait_for_selector(
                '[data-purpose="user-dropdown"]', timeout=8000
            )
            return True
        except:
            return False

    async def login_interactive(self) -> bool:
        """Interactive login - opens browser for user to login."""
        console.print("[yellow]Opening browser for Udemy login...[/yellow]")
        console.print("[yellow]Please log in manually (Google auth supported).[/yellow]")
        console.print(
            "[yellow]Take your time -- waiting up to 5 minutes without refreshing.[/yellow]"
        )

        await self.page.goto(self.LOGIN_URL)

        # Poll for login completion instead of blocking on input()
        try:
            await self.page.wait_for_url(
                lambda url: "login" not in url
                and "join" not in url
                and "signin" not in url
                and "accounts.google" not in url,
                timeout=300_000,  # 5 minutes
            )
        except:
            console.print("[red]Login timed out after 5 minutes. Please try again.[/red]")
            return False

        await asyncio.sleep(3)

        try:
            await self.page.goto(self.HOME_URL)
            await self.page.wait_for_selector(
                '[data-purpose="user-dropdown"]', timeout=10000
            )
            await self.save_cookies()
            console.print("[green]Login successful! Cookies saved.[/green]")
            return True
        except:
            console.print("[red]Login could not be verified. Please try again.[/red]")
            return False

    def _find_chrome(self) -> str:
        """Find Chrome executable path."""
        import os

        candidates = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(
                r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
            ),
        ]
        for path in candidates:
            if Path(path).exists():
                return path
        raise FileNotFoundError(
            "Chrome not found. Please install Google Chrome."
        )
