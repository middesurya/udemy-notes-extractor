# Session Summary - Udemy Notes Extractor

## What Was Accomplished

Successfully built and ran a complete Udemy course notes extractor that processed **70 lectures** from the "Complete MCP Bootcamp" course, generating **5,177 lines** of structured AI study notes.

## Key Problems Solved

### 1. Cloudflare Bot Protection (Major Blocker)
**Problem:** Udemy's API endpoints are protected by Cloudflare. Standard Playwright browsers get 403 on all API calls.
**Solution:** Switched to Chrome DevTools Protocol (CDP) approach:
- Launch real Chrome with `--remote-debugging-port=9222`
- Connect via Playwright's `connect_over_cdp()`
- This makes API requests appear as normal Chrome traffic, bypassing Cloudflare

### 2. Udemy DOM Selectors Changed
**Problem:** Original code used `data-purpose` selectors like `curriculum-section-container` which no longer exist in Udemy's UI.
**Solution:** Completely replaced DOM scraping with API interception:
- Course structure: Intercept `subscriber-curriculum-items` API response
- Transcripts: Fetch VTT caption files via `/api-2.0/users/me/subscribed-courses/{id}/lectures/{id}/`

### 3. Transcript Extraction Overhaul
**Problem:** Original approach clicked a "transcript toggle" button and scraped DOM cues. The toggle exists but cue containers are gone in new Udemy UI.
**Solution:** Switched to VTT captions API:
- Each lecture has a `captions` array with VTT file URLs
- Fetch the VTT file and parse it into clean text
- Much more reliable than DOM scraping

### 4. Windows Console Unicode
**Problem:** Checkmark characters (U+2713) crash on Windows cp1252 encoding.
**Solution:** Replaced Unicode symbols with ASCII alternatives (`OK` instead of checkmarks).

### 5. Google Auth Login
**Problem:** Original login waited for `input()` and refreshed the page every 5 seconds during polling.
**Solution:** Changed to `wait_for_url()` that watches for URL changes without navigating away, giving the user time to complete Google OAuth.

## Files Modified

| File | Change |
|------|--------|
| `browser.py` | Complete rewrite: Playwright -> CDP approach |
| `course_parser.py` | Complete rewrite: DOM scraping -> API interception |
| `transcript.py` | Complete rewrite: DOM scraping -> VTT captions API |
| `cli.py` | Updated flow, graceful skip on failed transcripts |
| `markdown.py` | Fixed Unicode characters for Windows |
| `config.py` | No changes needed |
| `models.py` | No changes needed |
| `database.py` | No changes needed |
| `claude_client.py` | No changes needed |
| `resources.py` | No changes needed |

## Architecture After Changes

```
Login Flow:
  Chrome CDP -> Udemy login page -> Wait for Google OAuth redirect -> Save cookies

Extract Flow:
  Chrome CDP + Cookies -> Navigate to course player
       |
       +-> Intercept curriculum API response (course structure)
       |
       +-> For each lecture:
              Fetch captions API -> Get VTT URL -> Parse VTT -> Clean text
              Send to Claude API -> Generate structured notes
              Save to SQLite (resumable)
       |
       +-> Compile all notes into single Markdown file
```

## Useful Commands

```bash
# Install project
pip install -e .

# Login (opens Chrome, supports Google auth)
python -m udemy_notes login

# Extract notes
python -m udemy_notes extract "https://www.udemy.com/course/SLUG/" --no-resources

# Resume interrupted extraction
python -m udemy_notes extract "https://www.udemy.com/course/SLUG/" --resume

# Check progress in database
python -c "import sqlite3; conn=sqlite3.connect('C:/Users/surya/.udemy_notes/progress.db'); print(dict(conn.execute('SELECT status, COUNT(*) FROM lectures GROUP BY status').fetchall()))"
```

## Important Notes

- Chrome must NOT be running when you start the tool (it launches its own Chrome instance)
- Cookies are saved at `~/.udemy_notes/cookies.json`
- Progress database at `~/.udemy_notes/progress.db`
- The `.env` file contains the Anthropic API key - never commit it
- The tool only works with courses you're enrolled in
