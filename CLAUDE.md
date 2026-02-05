# Udemy Notes Extractor

## Project Overview
Python CLI tool that extracts transcripts from Udemy courses and generates structured study notes using Claude AI.

## Tech Stack
- Python 3.10+
- Playwright (browser automation)
- Anthropic SDK (Claude API)
- Typer + Rich (CLI)
- Pydantic (settings)
- SQLite (progress tracking)

## Key Commands
- `udemy-notes login` - Save Udemy cookies
- `udemy-notes extract <URL>` - Extract notes from course

## Project Structure
```
vid_text/
├── src/
│   └── udemy_notes/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── config.py
│       ├── browser.py
│       ├── course_parser.py
│       ├── transcript.py
│       ├── resources.py
│       ├── claude_client.py
│       ├── markdown.py
│       └── database.py
├── pyproject.toml
├── .env.example
└── CLAUDE.md
```

## Development
- Install: `pip install -e .`
- Install Playwright: `playwright install chromium`
