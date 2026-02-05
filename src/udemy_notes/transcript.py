"""Extract transcripts from Udemy lectures."""
import asyncio
from playwright.async_api import Page
from rich.console import Console

console = Console()

class TranscriptError(Exception):
    """Raised when transcript extraction fails."""
    pass

class TranscriptExtractor:
    # Selectors
    TRANSCRIPT_TOGGLE = '[data-purpose="transcript-toggle"]'
    TRANSCRIPT_PANEL = '[data-purpose="transcript-panel"]'
    TRANSCRIPT_CUE = '[data-purpose="transcript-cue-container"] button'
    VIDEO_TITLE = '[data-purpose="video-title"]'

    def __init__(self, page: Page):
        self.page = page

    async def extract(self, lecture_url: str) -> str:
        """Extract transcript from lecture page."""
        await self.page.goto(lecture_url)
        await asyncio.sleep(2)  # Wait for page to load

        # Try to open transcript panel
        try:
            toggle = await self.page.wait_for_selector(self.TRANSCRIPT_TOGGLE, timeout=10000)
            await toggle.click()
            await asyncio.sleep(1)
        except Exception as e:
            raise TranscriptError(f"No transcript toggle found: {e}")

        # Extract transcript text
        try:
            await self.page.wait_for_selector(self.TRANSCRIPT_CUE, timeout=5000)
            cues = await self.page.query_selector_all(self.TRANSCRIPT_CUE)

            if not cues:
                raise TranscriptError("No transcript content found")

            texts = []
            for cue in cues:
                text = await cue.text_content()
                if text:
                    texts.append(text.strip())

            transcript = " ".join(texts)
            if not transcript:
                raise TranscriptError("Transcript is empty")

            return transcript

        except Exception as e:
            raise TranscriptError(f"Failed to extract transcript: {e}")

    async def get_lecture_title(self) -> str:
        """Get current lecture title."""
        try:
            elem = await self.page.wait_for_selector(self.VIDEO_TITLE, timeout=5000)
            return await elem.text_content() or "Unknown"
        except:
            return "Unknown"
