"""Download lecture resources (PDFs, code files, etc.)."""
import asyncio
from pathlib import Path
import httpx
from playwright.async_api import Page
from rich.console import Console

from .models import Resource

console = Console()

class ResourceDownloader:
    RESOURCE_TAB = '[data-purpose="tab-trigger-resources"]'
    RESOURCE_ITEM = '[data-purpose="resource-item"]'
    RESOURCE_LINK = 'a[download]'

    def __init__(self, page: Page, output_dir: Path):
        self.page = page
        self.output_dir = output_dir / "resources"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def download_lecture_resources(self, lecture_id: str) -> list[Resource]:
        """Download all resources for current lecture."""
        resources = []

        # Click resources tab
        try:
            tab = await self.page.wait_for_selector(self.RESOURCE_TAB, timeout=3000)
            await tab.click()
            await asyncio.sleep(0.5)
        except:
            return resources  # No resources tab

        # Find all resource links
        items = await self.page.query_selector_all(self.RESOURCE_ITEM)

        for item in items:
            link = await item.query_selector(self.RESOURCE_LINK)
            if not link:
                continue

            url = await link.get_attribute('href')
            name = await link.text_content() or "unknown"

            if url:
                resource = Resource(
                    name=name.strip(),
                    url=url,
                    file_type=self._get_file_type(name)
                )

                # Download the file
                local_path = await self._download_file(url, name, lecture_id)
                if local_path:
                    resource.downloaded = True
                    resource.local_path = local_path

                resources.append(resource)

        return resources

    def _get_file_type(self, filename: str) -> str:
        """Determine file type from filename."""
        ext = Path(filename).suffix.lower()
        type_map = {
            '.pdf': 'pdf',
            '.zip': 'zip',
            '.py': 'code',
            '.js': 'code',
            '.html': 'code',
            '.css': 'code',
            '.txt': 'text',
        }
        return type_map.get(ext, 'other')

    async def _download_file(self, url: str, name: str, lecture_id: str) -> str | None:
        """Download a file and return local path."""
        try:
            lecture_dir = self.output_dir / lecture_id
            lecture_dir.mkdir(exist_ok=True)

            # Sanitize filename
            safe_name = "".join(c if c.isalnum() or c in '.-_' else '_' for c in name)
            filepath = lecture_dir / safe_name

            async with httpx.AsyncClient() as client:
                response = await client.get(url, follow_redirects=True, timeout=60)
                response.raise_for_status()
                filepath.write_bytes(response.content)

            console.print(f"[dim]Downloaded: {safe_name}[/dim]")
            return str(filepath.relative_to(self.output_dir.parent))

        except Exception as e:
            console.print(f"[yellow]Failed to download {name}: {e}[/yellow]")
            return None
