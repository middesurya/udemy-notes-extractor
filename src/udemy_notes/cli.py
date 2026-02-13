"""Command-line interface for Udemy Notes Extractor."""
import asyncio
from pathlib import Path
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from .config import get_settings
from .browser import UdemyBrowser
from .course_parser import CourseParser
from .transcript import TranscriptExtractor, TranscriptError
from .resources import ResourceDownloader
from .claude_client import ClaudeClient
from .markdown import MarkdownCompiler
from .database import ProgressDB
from .models import LectureStatus

app = typer.Typer(name="udemy-notes", help="Extract notes from Udemy courses")
console = Console()

@app.command()
def login():
    """Login to Udemy and save cookies."""
    settings = get_settings()
    asyncio.run(_login(settings))

async def _login(settings):
    browser = UdemyBrowser(settings)
    await browser.start()
    try:
        await browser.login_interactive()
    finally:
        await browser.close()

@app.command()
def extract(
    course_url: str = typer.Argument(..., help="Udemy course URL"),
    output: Path = typer.Option(Path("./output"), "-o", "--output", help="Output directory"),
    resume: bool = typer.Option(False, "-r", "--resume", help="Resume from last progress"),
    no_resources: bool = typer.Option(False, "--no-resources", help="Skip resource download"),
    no_headless: bool = typer.Option(False, "--no-headless", help="Show browser window"),
):
    """Extract notes from a Udemy course."""
    settings = get_settings()
    settings.output_dir = output

    asyncio.run(_extract(settings, course_url, resume, not no_resources))

async def _extract(settings, course_url: str, resume: bool, download_resources: bool):
    console.print("[bold blue]Udemy Notes Extractor[/bold blue]")

    browser = UdemyBrowser(settings)
    db = ProgressDB(settings.db_path)

    await browser.start()

    try:
        # Auth
        with console.status("Authenticating..."):
            if not await browser.load_cookies():
                console.print("[yellow]No saved cookies. Please login first.[/yellow]")
                console.print("Run: [bold]udemy-notes login[/bold]")
                return

            if not await browser.is_logged_in():
                console.print("[red]Session expired. Please login again.[/red]")
                return

        console.print("[green]OK - Authenticated[/green]")

        # Parse course
        parser = CourseParser(browser.page, browser.context)
        course = await parser.parse(course_url)
        db.save_course(course)

        # Process lectures
        extractor = TranscriptExtractor(browser.page, int(course.id))
        downloader = ResourceDownloader(browser.page, settings.output_dir) if download_resources else None
        claude = ClaudeClient(settings)

        skipped = 0
        processed = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task("Processing lectures...", total=course.total_lectures)

            for section in course.sections:
                for lecture in section.lectures:
                    progress.update(task, description=f"[cyan]{lecture.title[:40]}...[/cyan]")

                    # Check if already done (resume mode)
                    if resume:
                        status, transcript, notes = db.get_lecture_status(lecture.id)
                        if status == LectureStatus.COMPLETED:
                            lecture.transcript = transcript
                            lecture.notes = notes
                            progress.advance(task)
                            processed += 1
                            continue

                    # Extract transcript via API
                    try:
                        lecture.transcript = await extractor.extract(lecture.id)
                        db.update_lecture(lecture.id, LectureStatus.TRANSCRIPT_EXTRACTED,
                                         transcript=lecture.transcript)
                    except TranscriptError as e:
                        console.print(f"\n[yellow]SKIP: No transcript for '{lecture.title}' - {e}[/yellow]")
                        db.update_lecture(lecture.id, LectureStatus.FAILED)
                        skipped += 1
                        progress.advance(task)
                        continue

                    # Download resources
                    if downloader:
                        lecture.resources = await downloader.download_lecture_resources(lecture.id)

                    # Generate notes
                    lecture.notes = await claude.generate_notes(
                        transcript=lecture.transcript,
                        lecture_title=lecture.title,
                        section_title=section.title,
                        course_title=course.title
                    )

                    db.update_lecture(lecture.id, LectureStatus.COMPLETED,
                                     transcript=lecture.transcript, notes=lecture.notes)
                    processed += 1
                    progress.advance(task)

                    # Rate limiting
                    await asyncio.sleep(2)

        # Compile markdown
        compiler = MarkdownCompiler(settings.output_dir)
        content = compiler.compile(course)
        filepath = compiler.save(course, content)

        console.print(f"\n[bold green]OK - Notes saved to: {filepath}[/bold green]")
        console.print(f"[dim]Processed: {processed}, Skipped: {skipped}[/dim]")

    finally:
        await browser.close()

if __name__ == "__main__":
    app()
