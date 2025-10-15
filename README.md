# WebSim MVP

Minimal end‑to‑end prototype of the archived websim.ai experience. The goal is to keep the stack lightweight and runnable locally while covering the critical flow:

1. User enters a prompt in the browser-like search bar.
2. Backend generator calls Anthropic (Claude Sonnet 4.5 by default) to produce HTML.
3. Resulting page is persisted to SQLite and immediately viewable in the local preview.

You can later swap the HTML generator for a real LLM pipeline, enhance styling, or add discovery surfaces without changing the core plumbing.

## Stack

- **Flask** serves API endpoints and static assets.
- **SQLite** stores generated pages (`app.db`).
- **Anthropic Python SDK** sends prompts to Claude Sonnet 4.5 and returns finished HTML.
- **Plain HTML/JS** frontend with a top search bar, live preview, and simple history list.

## Getting Started

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# required Anthropic credentials for generation
export ANTHROPIC_API_KEY=sk-your-key
python app.py
```

Open http://127.0.0.1:8000/ and try a prompt. The preview will load instantly, and the right-hand history lets you re-open prior generations.

Generated pages are served at `/pages/<id>`; check the Flask logs for the IDs or inspect `app.db` with any SQLite tooling.

### Anthropic configuration

The generator pulls credentials and options from environment variables:

| Variable | Description | Default |
| -------- | ----------- | ------- |
| `ANTHROPIC_API_KEY` | **Required.** API key for Claude Sonnet. | — |
| `ANTHROPIC_MODEL` | Override the model name. | `claude-3-5-sonnet-20241022` |
| `ANTHROPIC_MAX_OUTPUT_TOKENS` | Maximum tokens in the HTML response. | `4096` |

If any call fails, the API response is surfaced in the UI.

## Project Layout

```
app.py             # Flask app, API routes, Anthropic-backed generator, DB setup
app.db             # Created on first run (SQLite)
requirements.txt   # Python dependencies
static/
    └── index.html # Frontend UI/logic
```

## Customising the Generator

`render_page(prompt)` in `app.py` handles the Anthropic call and output sanitisation. Swap it for another provider or expand the system prompt/temperature to tune the output. As long as the function returns a full HTML string, the rest of the flow will continue working.

If the generator needs asynchronous work or multiple steps, consider:

- Writing queue/resume logic in `/api/generate`.
- Returning a job ID and polling/streaming status updates from the frontend.

## Extending the MVP

- **User Accounts:** Bolt on authentication (Supabase, Auth.js, etc.) and attach generated pages to users.
- **Media Assets:** Save screenshots or additional files alongside HTML in object storage or the filesystem.
- **Discovery Feeds:** Build list endpoints (e.g. `/api/feed/trending`) and surface them in the UI.
- **Analytics:** Instrument page views, likes, bookmarks, etc., mirroring the archived behaviour.

This base keeps the critical path simple—generate, persist, view—so you can evolve it without fighting legacy complexity.
