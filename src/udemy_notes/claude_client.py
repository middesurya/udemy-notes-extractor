"""Claude API client for note generation."""
import asyncio
from anthropic import Anthropic
from tenacity import retry, stop_after_attempt, wait_exponential
from rich.console import Console

from .config import Settings

console = Console()

class ClaudeClient:
    def __init__(self, settings: Settings):
        self.client = Anthropic(api_key=settings.anthropic_api_key.get_secret_value())
        self.model = settings.claude_model
        self.max_tokens = settings.max_tokens

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=4, max=60))
    async def generate_notes(
        self,
        transcript: str,
        lecture_title: str,
        section_title: str,
        course_title: str
    ) -> str:
        """Generate structured notes from transcript."""
        prompt = f"""You are an expert at creating study notes from video lecture transcripts.

Course: {course_title}
Section: {section_title}
Lecture: {lecture_title}

Create comprehensive study notes from the following transcript. The notes should include:

1. **Key Concepts**: List the main concepts covered with clear explanations
2. **Important Points**: Bullet points of critical information
3. **Code Examples**: If any code is mentioned, format it in code blocks
4. **Definitions**: Define any technical terms introduced
5. **Summary**: A brief 2-3 sentence summary at the end

Use Markdown formatting. Be thorough but concise. Focus on educational value.

---
TRANSCRIPT:
{transcript}
---

Generate the study notes:"""

        # Run sync client in executor
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[{"role": "user", "content": prompt}]
            )
        )

        return response.content[0].text
