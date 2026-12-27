#!/usr/bin/env python3
"""Sweater Digest Agent — a personal agent for Fly.io Hack-mas 2026.

Runs on a Fly.io Sprite and reads the owner's GitHub activity through a
Sprites connector: the Sprite calls the connector gateway URL and Fly.io
attaches the stored GitHub credential, so no token ever lives on the Sprite.

Configuration (environment):
  GITHUB_CONNECTOR_URL  Gateway base URL for the GitHub connector, e.g.
                        http://sprite.internal/v1/gateway/github/<connection_id>
                        (Sprites 2) — see `sprite-env connectors find github`.
                        When unset, falls back to the public GitHub API
                        (unauthenticated, public data only) for local testing.
  GITHUB_USER           GitHub username to digest (default: Pras454).
  PORT                  HTTP port (default: 8080).
"""

import html
import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

GITHUB_USER = os.environ.get("GITHUB_USER", "Pras454")
CONNECTOR_URL = os.environ.get("GITHUB_CONNECTOR_URL", "").rstrip("/")
PUBLIC_API = "https://api.github.com"


def api_base() -> str:
    """Connector gateway when configured, public API otherwise."""
    return CONNECTOR_URL or PUBLIC_API


def fetch_json(path: str):
    """GET a GitHub REST path. No Authorization header is ever sent:
    through the connector, Fly.io injects the credential itself."""
    req = urllib.request.Request(
        api_base() + path,
        headers={"Accept": "application/vnd.github+json",
                 "User-Agent": "sweater-digest-agent"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_digest(user: str) -> dict:
    repos = fetch_json(f"/users/{user}/repos?sort=updated&per_page=10")
    issues = fetch_json(
        f"/search/issues?q=author:{user}+is:open&per_page=10")
    return {
        "user": user,
        "via_connector": bool(CONNECTOR_URL),
        "repos": [
            {"name": r["name"], "url": r["html_url"],
             "updated_at": r["updated_at"],
             "open_issues": r["open_issues_count"]}
            for r in repos
        ],
        "open_items": [
            {"title": i["title"], "url": i["html_url"],
             "kind": "pull request" if "pull_request" in i else "issue",
             "updated_at": i["updated_at"]}
            for i in issues.get("items", [])
        ],
    }


def render_html(digest: dict) -> str:
    repo_rows = "".join(
        f'<li>🧶 <a href="{html.escape(r["url"])}">{html.escape(r["name"])}</a>'
        f' — {r["open_issues"]} open, updated {html.escape(r["updated_at"][:10])}</li>'
        for r in digest["repos"]) or "<li>No repositories found.</li>"
    item_rows = "".join(
        f'<li>🎄 [{html.escape(i["kind"])}] '
        f'<a href="{html.escape(i["url"])}">{html.escape(i["title"])}</a>'
        f' — updated {html.escape(i["updated_at"][:10])}</li>'
        for i in digest["open_items"]) or "<li>Nothing open. Cozy!</li>"
    source = ("Sprites GitHub connector (key never touches the Sprite)"
              if digest["via_connector"] else "public GitHub API (local test)")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Sweater Digest Agent</title>
<style>
 body {{ font-family: Georgia, serif; background: #7a1f1f; color: #fff8e7;
        margin: 0; padding: 2rem; }}
 .sweater {{ max-width: 44rem; margin: auto; background: #14532d;
   border: 6px dashed #facc15; border-radius: 1rem; padding: 1.5rem 2rem; }}
 h1 {{ text-align: center; letter-spacing: .05em; }}
 a {{ color: #fde68a; }} li {{ margin: .35rem 0; }}
 .stripe {{ text-align: center; font-size: 1.4rem; letter-spacing: .6rem; }}
</style></head><body><div class="sweater">
<p class="stripe">🧶🎄🧶🎄🧶</p>
<h1>Sweater Digest Agent</h1>
<p>A personal agent living on a Fly.io Sprite, knitting a daily digest of
<strong>{html.escape(digest["user"])}</strong>'s GitHub work via the {source}.</p>
<h2>Recently updated repositories</h2><ul>{repo_rows}</ul>
<h2>Open issues &amp; pull requests</h2><ul>{item_rows}</ul>
<p class="stripe">🎄🧶🎄🧶🎄</p>
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (http.server API)
        try:
            if self.path == "/health":
                body, ctype = b'{"ok": true}', "application/json"
            elif self.path == "/digest.json":
                body = json.dumps(build_digest(GITHUB_USER)).encode()
                ctype = "application/json"
            elif self.path == "/":
                body = render_html(build_digest(GITHUB_USER)).encode()
                ctype = "text/html; charset=utf-8"
            else:
                self.send_response(404)
                self.end_headers()
                return
        except Exception as exc:  # surface upstream errors, never crash
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(exc)}).encode())
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep Sprite logs quiet
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Sweater Digest Agent on :{port} "
          f"(connector={'yes' if CONNECTOR_URL else 'no, public API'})")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
