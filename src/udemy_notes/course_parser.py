"""Parse Udemy course structure."""
import re
import asyncio
from playwright.async_api import Page
from rich.console import Console

from .models import Course, Section, Lecture

console = Console()

class CourseParser:
    # Selectors
    COURSE_TITLE = 'h1[data-purpose="lead-title"]'
    INSTRUCTOR = '[data-purpose="instructor-name-top"] a'
    CURRICULUM = '[data-purpose="curriculum-section-container"]'
    SECTION_TITLE = '[data-purpose="section-panel-title"]'
    SECTION_TOGGLE = '[data-purpose="section-panel-title"]'
    LECTURE_ITEM = '[data-purpose="curriculum-item-link"]'
    LECTURE_TITLE = '[data-purpose="item-title"]'

    def __init__(self, page: Page):
        self.page = page

    async def parse(self, course_url: str) -> Course:
        """Parse course structure from URL."""
        console.print(f"[blue]Parsing course: {course_url}[/blue]")
        await self.page.goto(course_url)
        await self.page.wait_for_selector(self.CURRICULUM, timeout=15000)

        # Extract metadata
        title = await self._get_text(self.COURSE_TITLE) or "Unknown Course"
        instructor = await self._get_text(self.INSTRUCTOR) or "Unknown"
        course_id = self._extract_course_id(course_url)

        # Expand all sections
        await self._expand_all_sections()

        # Parse sections
        sections = await self._parse_sections()

        course = Course(
            id=course_id,
            title=title.strip(),
            url=course_url,
            instructor=instructor.strip(),
            sections=sections
        )
        console.print(f"[green]Found {course.total_lectures} lectures in {len(sections)} sections[/green]")
        return course

    async def _get_text(self, selector: str) -> str | None:
        """Get text content from selector."""
        try:
            elem = await self.page.wait_for_selector(selector, timeout=5000)
            return await elem.text_content() if elem else None
        except:
            return None

    def _extract_course_id(self, url: str) -> str:
        """Extract course ID from URL."""
        match = re.search(r'/course/([^/]+)', url)
        return match.group(1) if match else "unknown"

    async def _expand_all_sections(self) -> None:
        """Expand all collapsed sections."""
        toggles = await self.page.query_selector_all(self.SECTION_TOGGLE)
        for toggle in toggles:
            try:
                aria_expanded = await toggle.get_attribute('aria-expanded')
                if aria_expanded == 'false':
                    await toggle.click()
                    await asyncio.sleep(0.3)
            except:
                pass

    async def _parse_sections(self) -> list[Section]:
        """Parse all sections."""
        sections = []
        section_containers = await self.page.query_selector_all(self.CURRICULUM)

        for idx, container in enumerate(section_containers):
            title_elem = await container.query_selector(self.SECTION_TITLE)
            title = await title_elem.text_content() if title_elem else f"Section {idx + 1}"

            lectures = await self._parse_lectures(container)
            sections.append(Section(
                id=str(idx),
                title=title.strip(),
                lectures=lectures
            ))

        return sections

    async def _parse_lectures(self, section_elem) -> list[Lecture]:
        """Parse lectures within a section."""
        lectures = []
        items = await section_elem.query_selector_all(self.LECTURE_ITEM)

        for item in items:
            href = await item.get_attribute('href') or ""
            title_elem = await item.query_selector(self.LECTURE_TITLE)
            title = await title_elem.text_content() if title_elem else "Unknown"

            lecture_id = self._extract_lecture_id(href)
            lectures.append(Lecture(
                id=lecture_id,
                title=title.strip(),
                url=f"https://www.udemy.com{href}" if href.startswith('/') else href
            ))

        return lectures

    def _extract_lecture_id(self, url: str) -> str:
        """Extract lecture ID from URL."""
        match = re.search(r'/lecture/(\d+)', url)
        return match.group(1) if match else "unknown"
