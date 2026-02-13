"""Extract transcripts from Udemy lectures via captions API."""
import asyncio
import re
from playwright.async_api import Page
from rich.console import Console

console = Console()


class TranscriptError(Exception):
    """Raised when transcript extraction fails."""
    pass


class TranscriptExtractor:
    def __init__(self, page: Page, course_id: int):
        self.page = page
        self.course_id = course_id

    async def extract(self, lecture_id: str) -> str:
        """Extract transcript by fetching captions VTT via Udemy API."""
        # Step 1: Get caption URL from lecture API
        caption_url = await self._get_caption_url(lecture_id)

        # Step 2: Fetch and parse the VTT file
        vtt_text = await self._fetch_vtt(caption_url)

        # Step 3: Parse VTT into plain text
        transcript = self._parse_vtt(vtt_text)

        if not transcript.strip():
            raise TranscriptError("Transcript is empty after parsing VTT")

        return transcript

    async def _get_caption_url(self, lecture_id: str) -> str:
        """Get the VTT caption URL from Udemy's lecture API."""
        api_url = (
            f"/api-2.0/users/me/subscribed-courses/{self.course_id}"
            f"/lectures/{lecture_id}/"
            f"?fields[lecture]=asset,title"
            f"&fields[asset]=captions,title,time_estimation"
        )

        result = await self.page.evaluate(
            """(url) => {
            return fetch(url, {credentials: 'include'})
                .then(r => r.ok ? r.json() : Promise.reject('HTTP ' + r.status))
                .catch(e => ({error: String(e)}));
        }""",
            api_url,
        )

        if isinstance(result, dict) and "error" in result:
            raise TranscriptError(f"Lecture API failed: {result['error']}")

        captions = result.get("asset", {}).get("captions", [])
        if not captions:
            raise TranscriptError("No captions available for this lecture")

        # Prefer English, fall back to first available
        for cap in captions:
            locale = cap.get("locale_id", "")
            if locale.startswith("en"):
                return cap["url"]

        return captions[0]["url"]

    async def _fetch_vtt(self, url: str) -> str:
        """Fetch VTT file content."""
        result = await self.page.evaluate(
            """(url) => {
            return fetch(url)
                .then(r => r.ok ? r.text() : Promise.reject('HTTP ' + r.status))
                .catch(e => ({error: String(e)}));
        }""",
            url,
        )

        if isinstance(result, dict) and "error" in result:
            raise TranscriptError(f"Failed to fetch VTT: {result['error']}")

        return result

    def _parse_vtt(self, vtt_text: str) -> str:
        """Parse WebVTT content into plain text transcript."""
        lines = vtt_text.strip().split("\n")
        texts = []
        seen = set()

        for line in lines:
            line = line.strip()
            # Skip header, timestamps, cue numbers, and empty lines
            if not line:
                continue
            if line.startswith("WEBVTT"):
                continue
            if line.startswith("NOTE"):
                continue
            if re.match(r"^\d+$", line):
                continue
            if re.match(r"\d{2}:\d{2}[:.]\d{2}", line):
                continue
            # Remove VTT formatting tags
            clean = re.sub(r"<[^>]+>", "", line)
            clean = clean.strip()
            if clean and clean not in seen:
                seen.add(clean)
                texts.append(clean)

        return " ".join(texts)
