# WebSim MVP

Minimal end‑to‑end prototype of the archived websim.ai experience. The goal is to keep the stack lightweight and runnable entirely offline while covering the critical flow:

1. User enters a prompt in the browser-like search bar.
2. Backend “generator” turns it into HTML (currently a templated stub).
3. Resulting page is persisted to SQLite and immediately viewable in the local preview.

You can later swap the HTML generator for a real LLM pipeline, enhance styling, or add discovery surfaces without changing the core plumbing.

## Stack

- **Flask** serves API endpoints and static assets.
- **SQLite** stores generated pages (`mvp/app.db`).
- **Plain HTML/JS** frontend with a top search bar, live preview, and simple history list.

## Getting Started

```bash
cd mvp
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8000/ and try a prompt. The preview will load instantly, and the right-hand history lets you re-open prior generations.

Generated pages are served at `/pages/<id>`; check the Flask logs for the IDs or inspect `app.db` with any SQLite tooling.

## Project Layout

```
mvp/
├── app.py             # Flask app, API routes, HTML generator, DB setup
├── app.db             # Created on first run (SQLite)
├── requirements.txt   # Python dependencies
└── static/
    └── index.html     # Frontend UI/logic
```

## Customising the Generator

`render_page(prompt)` in `app.py` currently emits a friendly placeholder layout. Replace its implementation with calls to your preferred LLM or template engine. As long as it returns an HTML string, the rest of the flow will continue working.

If the generator needs asynchronous work or multiple steps, consider:

- Writing queue/resume logic in `/api/generate`.
- Returning a job ID and polling/streaming status updates from the frontend.

## Extending the MVP

- **User Accounts:** Bolt on authentication (Supabase, Auth.js, etc.) and attach generated pages to users.
- **Media Assets:** Save screenshots or additional files alongside HTML in object storage or the filesystem.
- **Discovery Feeds:** Build list endpoints (e.g. `/api/feed/trending`) and surface them in the UI.
- **Analytics:** Instrument page views, likes, bookmarks, etc., mirroring the archived behaviour.

This base keeps the critical path simple—generate, persist, view—so you can evolve it without fighting legacy complexity.
