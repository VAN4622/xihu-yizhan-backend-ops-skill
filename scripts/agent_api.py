#!/usr/bin/env python3
"""
Minimal CLI for the agent-facing admin API.

Examples:
  python scripts/agent_api.py token --scope dashboard.read
  python scripts/agent_api.py request GET /agent/dashboard/summary --scope dashboard.read
  python scripts/agent_api.py request POST /agent/announcements --scope content.publish --body-file payload.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def getenv_required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def normalize_base_url(raw: str) -> str:
    value = raw.strip().rstrip("/")
    if not value:
        raise SystemExit("AGENT_API_BASE_URL is empty")
    return value


def reject_localhost(base_url: str) -> None:
    parsed = urllib.parse.urlparse(base_url)
    host = (parsed.hostname or "").lower()
    if host in {"localhost", "127.0.0.1", "::1"}:
        raise SystemExit(
            "AGENT_API_BASE_URL points to localhost. This will not work from a remote agent host."
        )


def request_json(
    method: str,
    url: str,
    headers: dict[str, str] | None = None,
    body: dict | list | None = None,
) -> dict:
    payload = None
    request_headers = {"Accept": "application/json"}
    if headers:
        request_headers.update(headers)
    if body is not None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        request_headers["Content-Type"] = "application/json"

    request = urllib.request.Request(
        url=url,
        data=payload,
        headers=request_headers,
        method=method.upper(),
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        content = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {content}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"Network error: {exc.reason}") from exc

    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Response is not valid JSON: {content}") from exc


def exchange_token(scope: str | None) -> dict:
    base_url = normalize_base_url(getenv_required("AGENT_API_BASE_URL"))
    reject_localhost(base_url)

    payload = {
        "client_id": getenv_required("AGENT_CLIENT_ID"),
        "client_secret": getenv_required("AGENT_CLIENT_SECRET"),
    }
    resolved_scope = (scope or os.getenv("AGENT_DEFAULT_SCOPE", "")).strip()
    if resolved_scope:
        payload["scope"] = resolved_scope

    return request_json("POST", f"{base_url}/agent/auth/token", body=payload)


def load_body(args: argparse.Namespace) -> dict | list | None:
    if args.body is not None and args.body_file is not None:
        raise SystemExit("Use either --body or --body-file, not both.")

    if args.body is not None:
        return json.loads(args.body)

    if args.body_file is not None:
        with open(args.body_file, "r", encoding="utf-8") as handle:
            return json.load(handle)

    return None


def build_url(base_url: str, path: str, query_items: list[str]) -> str:
    clean_path = path if path.startswith("/") else f"/{path}"
    url = f"{base_url}{clean_path}"
    if query_items:
        url = f"{url}?{'&'.join(query_items)}"
    return url


def main() -> int:
    parser = argparse.ArgumentParser(description="Call the agent-facing admin API.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    token_parser = subparsers.add_parser("token", help="Exchange client credentials for a token.")
    token_parser.add_argument("--scope", help="Space-delimited scope string.")

    request_parser = subparsers.add_parser("request", help="Make an authenticated request.")
    request_parser.add_argument("method", help="HTTP method, e.g. GET or POST")
    request_parser.add_argument("path", help="Path under the API base, e.g. /agent/me")
    request_parser.add_argument("--scope", help="Scope string for token exchange.")
    request_parser.add_argument("--body", help="Inline JSON body.")
    request_parser.add_argument("--body-file", help="Path to a UTF-8 JSON file.")
    request_parser.add_argument(
        "--query",
        action="append",
        default=[],
        help="Raw query item such as limit=20. Repeat as needed.",
    )

    args = parser.parse_args()

    if args.command == "token":
        response = exchange_token(args.scope)
        print(json.dumps(response, ensure_ascii=False, indent=2))
        return 0

    if args.command == "request":
        token_response = exchange_token(args.scope)
        access_token = token_response.get("data", {}).get("access_token")
        if not access_token:
            raise SystemExit(f"Token exchange did not return access_token: {token_response}")

        base_url = normalize_base_url(getenv_required("AGENT_API_BASE_URL"))
        reject_localhost(base_url)
        body = load_body(args)
        response = request_json(
            args.method,
            build_url(base_url, args.path, args.query),
            headers={"Authorization": f"Bearer {access_token}"},
            body=body,
        )
        print(json.dumps(response, ensure_ascii=False, indent=2))
        return 0

    raise SystemExit(f"Unknown command: {args.command}")


if __name__ == "__main__":
    sys.exit(main())
