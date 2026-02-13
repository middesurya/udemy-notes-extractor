# Udemy Notes Extractor

A Python CLI tool that automatically extracts transcripts from Udemy courses and generates structured study notes using Claude AI.

## What It Does

1. **Authenticates** with your Udemy account via browser login (supports Google auth)
2. **Parses** the full course curriculum using Udemy's internal API
3. **Extracts transcripts** from every video lecture via VTT captions API
4. **Generates study notes** for each lecture using Claude AI (Anthropic)
5. **Compiles everything** into a single, well-structured Markdown file with table of contents

## Output Format

Each lecture gets structured notes with:
- **Key Concepts** - Main ideas with clear explanations
- **Important Points** - Critical information as bullet points
- **Code Examples** - Formatted code blocks when applicable
- **Definitions** - Technical terms explained
- **Summary** - 2-3 sentence recap

## Quick Start

```bash
# Install
pip install -e .

# Set your Anthropic API key
# Create a .env file with: ANTHROPIC_API_KEY=sk-ant-xxx

# Login to Udemy (opens Chrome, supports Google auth)
python -m udemy_notes login

# Extract notes from any course you're enrolled in
python -m udemy_notes extract "https://www.udemy.com/course/your-course-slug/"
```

## Requirements

- Python 3.10+
- Google Chrome installed
- Anthropic API key
- Udemy account with course enrollment

## How It Works (Technical)

### Browser Automation via CDP
Uses Chrome DevTools Protocol (CDP) instead of standard Playwright to bypass Cloudflare bot protection on Udemy's API endpoints. Launches Chrome with `--remote-debugging-port` and connects via Playwright's CDP client.

### Course Parsing via API Interception
Instead of scraping the DOM (which is fragile), intercepts the `subscriber-curriculum-items` API response when the course player loads. This gives us the complete course structure with lecture IDs, titles, durations, and asset types.

### Transcript Extraction via VTT Captions
Fetches transcripts through Udemy's captions API (`/api-2.0/users/me/subscribed-courses/{id}/lectures/{id}/`) which returns VTT caption file URLs. The VTT files are parsed into clean plain text.

### Note Generation
Each transcript is sent to Claude AI with a structured prompt that produces consistent, educational notes.

### Resumability
SQLite database tracks progress per lecture. Use `--resume` flag to continue interrupted extractions.

## CLI Options

```
python -m udemy_notes extract <URL> [OPTIONS]

Options:
  -o, --output PATH      Output directory (default: ./output)
  -r, --resume           Resume from last progress
  --no-resources         Skip downloading PDFs/attachments
  --no-headless          Show browser window (for debugging)
```

## Project Structure

```
src/udemy_notes/
├── cli.py              # CLI commands (login, extract)
├── config.py           # Pydantic settings management
├── models.py           # Data models (Course, Section, Lecture)
├── browser.py          # Chrome CDP browser automation
├── course_parser.py    # API interception for course structure
├── transcript.py       # VTT captions API transcript extraction
├── resources.py        # PDF/attachment downloader
├── claude_client.py    # Anthropic Claude API client
├── markdown.py         # Markdown note compiler
└── database.py         # SQLite progress tracking
```

## License

MIT
