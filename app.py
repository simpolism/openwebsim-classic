from __future__ import annotations

import datetime as dt
import html
import logging
import os
import sqlite3
import uuid
from pathlib import Path

from anthropic import APIError, APIStatusError, Anthropic
from flask import Flask, Response, jsonify, request, send_from_directory


APP_ROOT = Path(__file__).resolve().parent
DB_PATH = APP_ROOT / "app.db"

app = Flask(__name__, static_folder="static", static_url_path="")
logger = logging.getLogger(__name__)

ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")
ANTHROPIC_MAX_OUTPUT_TOKENS = int(os.getenv("ANTHROPIC_MAX_OUTPUT_TOKENS", "8096"))

_anthropic_client: Anthropic | None = None


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pages (
                id TEXT PRIMARY KEY,
                prompt TEXT NOT NULL,
                html TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


_db_initialized = False


def ensure_db() -> None:
    global _db_initialized
    if not _db_initialized:
        init_db()
        _db_initialized = True


@app.before_request
def _before_request() -> None:
    ensure_db()


SYSTEM_PROMPT = """You are an expert frontend engineer and visual designer.
Generate fully self-contained HTML documents given a concept description.
- Output MUST be a complete HTML document starting with <!DOCTYPE html>.
- Include <meta charset="utf-8"> and responsive viewport tags.
- Use modern, accessible design with inline <style> blocks only (no external assets).
- Prefer semantic sections, meaningful headings, buttons, and cards.
- Compose a cohesive theme inspired by the prompt: colors, typography, layout.
- If interactions are useful, embed lightweight JavaScript within <script> tags.
- Never include triple backticks or commentary; return pure HTML only."""


def get_anthropic_client() -> Anthropic:
    global _anthropic_client
    if _anthropic_client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY environment variable is required to generate pages."
            )
        _anthropic_client = Anthropic(api_key=api_key)
    return _anthropic_client


def render_page(prompt: str) -> str:
    client = get_anthropic_client()
    user_message = (
        "Create a beautiful, production-quality single-page website for the following idea:\n\n"
        f"{prompt.strip()}\n\n"
        "Return only the HTML document."
    )

    try:
        response = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=ANTHROPIC_MAX_OUTPUT_TOKENS,
            temperature=1,
            system=SYSTEM_PROMPT,
            thinking={"type": "enabled", "budget_tokens": 2048},
            messages=[{"role": "user", "content": [{"type": "text", "text": user_message}]}],
        )
    except (APIStatusError, APIError) as exc:
        logger.error("Anthropic API error: %s", exc)
        raise RuntimeError("Content generation failed due to an upstream error.") from exc

    html_parts: list[str] = []
    for block in response.content:
        if block.type == "text":
            html_parts.append(block.text)

    html_content = "".join(html_parts).strip()
    if not html_content:
        raise RuntimeError("The generator returned an empty response.")

    if "<html" not in html_content.lower():
        safe_prompt = html.escape(prompt.strip() or "Generated Page")
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{safe_prompt}</title>
</head>
<body>
  {html_content}
</body>
</html>"""

    return html_content


@app.route("/")
def root() -> Response:
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/pages", methods=["GET"])
def get_pages() -> Response:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, prompt, created_at FROM pages ORDER BY created_at DESC"
        ).fetchall()
    return jsonify(
        [{"id": row["id"], "prompt": row["prompt"], "created_at": row["created_at"]} for row in rows]
    )


@app.route("/api/pages/<page_id>", methods=["GET"])
def get_page_detail(page_id: str) -> Response:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, prompt, html, created_at FROM pages WHERE id = ?", (page_id,)
        ).fetchone()
    if row is None:
        return jsonify({"error": "Not found"}), 404
    return jsonify(dict(row))


@app.route("/pages/<page_id>", methods=["GET"])
def serve_page(page_id: str) -> Response:
    with get_conn() as conn:
        row = conn.execute("SELECT html FROM pages WHERE id = ?", (page_id,)).fetchone()
    if row is None:
        return Response("Page not found", status=404)
    return Response(row["html"], mimetype="text/html")


@app.route("/api/generate", methods=["POST"])
def generate() -> Response:
    try:
        payload = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON"}), 400

    prompt = str(payload.get("prompt", "")).strip()
    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400

    page_id = uuid.uuid4().hex[:12]
    try:
        html_content = render_page(prompt)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502
    except Exception as exc:
        logger.exception("Unexpected generation failure")
        return jsonify({"error": "Unexpected generation failure"}), 500

    created_at = dt.datetime.utcnow().isoformat()

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO pages (id, prompt, html, created_at) VALUES (?, ?, ?, ?)",
            (page_id, prompt, html_content, created_at),
        )
        conn.commit()

    return jsonify({"id": page_id, "prompt": prompt, "html": html_content, "created_at": created_at})


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=8000, debug=True)


if __name__ == "__main__":
    ensure_db()
    main()
