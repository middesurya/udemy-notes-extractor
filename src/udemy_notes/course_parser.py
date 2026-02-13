"""Parse Udemy course structure via API interception."""
import re
import asyncio
import json
from playwright.async_api import Page, BrowserContext
from rich.console import Console

from .models import Course, Section, Lecture

console = Console()

COURSE_SLUG = "complete-mcp-bootcamp-build-next-gen-ai-agents-with-mcp"


class CourseParser:
    def __init__(self, page: Page, context: BrowserContext):
        self.page = page
        self.context = context

    async def parse(self, course_url: str) -> Course:
        """Parse course structure by intercepting the curriculum API response."""
        console.print(f"[blue]Parsing course: {course_url}[/blue]")

        course_slug = self._extract_slug(course_url)
        curriculum_data = {}
        course_info = {}

        async def handle_response(response):
            url = response.url
            try:
                if "subscriber-curriculum-items" in url and response.status == 200:
                    curriculum_data["body"] = await response.json()
                if (
                    "/api-2.0/courses/" in url
                    and "fields[course]=title" in url
                    and response.status == 200
                ):
                    course_info["body"] = await response.json()
            except:
                pass

        self.page.on("response", handle_response)

        # Navigate to course player which triggers the API calls
        learn_url = f"https://www.udemy.com/course/{course_slug}/learn/"
        await self.page.goto(learn_url, wait_until="domcontentloaded", timeout=60000)

        # Wait for API responses
        for _ in range(30):
            if "body" in curriculum_data:
                break
            await asyncio.sleep(1)

        self.page.remove_listener("response", handle_response)

        if "body" not in curriculum_data:
            raise RuntimeError(
                "Failed to intercept curriculum API. "
                "Make sure you're enrolled in the course."
            )

        # Extract course metadata
        info = course_info.get("body", {})
        title = info.get("title", "Unknown Course")
        instructor = "Unknown"
        instructors = info.get("visible_instructors", [])
        if instructors:
            instructor = instructors[0].get("display_name", "Unknown")

        # Parse curriculum
        sections = self._parse_curriculum(
            curriculum_data["body"], course_slug
        )

        # Get numeric course ID from API response
        numeric_id = str(info.get("id", course_slug))

        course = Course(
            id=numeric_id,
            title=title.strip(),
            url=course_url,
            instructor=instructor.strip(),
            sections=sections,
        )
        console.print(
            f"[green]Found {course.total_lectures} lectures in "
            f"{len(sections)} sections[/green]"
        )
        return course

    def _parse_curriculum(
        self, data: dict, course_slug: str
    ) -> list[Section]:
        """Parse the curriculum API response into sections and lectures."""
        sections = []
        current_section = None

        for item in data.get("results", []):
            _class = item.get("_class", "")

            if _class == "chapter":
                current_section = Section(
                    id=str(item["id"]),
                    title=item["title"].strip(),
                )
                sections.append(current_section)

            elif _class == "lecture" and current_section is not None:
                asset = item.get("asset", {})
                asset_type = asset.get("asset_type", "")

                # Only include video lectures (skip articles, quizzes)
                if asset_type != "Video":
                    continue

                lecture_id = str(item["id"])
                duration = asset.get("time_estimation", 0)
                url = (
                    f"https://www.udemy.com/course/{course_slug}"
                    f"/learn/lecture/{lecture_id}"
                )

                current_section.lectures.append(
                    Lecture(
                        id=lecture_id,
                        title=item["title"].strip(),
                        url=url,
                        duration=self._format_duration(duration),
                    )
                )

        # Filter out empty sections
        return [s for s in sections if s.lectures]

    def _extract_slug(self, url: str) -> str:
        """Extract course slug from URL."""
        match = re.search(r"/course/([^/]+)", url)
        return match.group(1) if match else "unknown"

    def _format_duration(self, seconds: int) -> str:
        """Format seconds into mm:ss."""
        m, s = divmod(seconds, 60)
        return f"{m}:{s:02d}"
