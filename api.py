import json
import time
import urllib.parse
from typing import Tuple, List, Optional

import httpx

HEADERS_SHARED = {
    "Referer": "https://civitai.com/generate"
}

BASE_TRPC = "https://civitai.com/api/trpc/orchestrator.queryGeneratedImages"


def _build_url(cursor: Optional[str], tags: List[str]):
    # The Civitai tRPC endpoint rejects a literal `null` for `cursor`.
    # Only include the `cursor` key when a non-None value is provided.
    json_payload = {"authed": True, "tags": ["gen"] + tags}

    if cursor is not None:
        json_payload["cursor"] = cursor

    params = {"json": json_payload}
    return f"{BASE_TRPC}?input={urllib.parse.quote(json.dumps(params))}"


def get_generations(cursor: Optional[str], tags: List[str], api_key: str) -> Tuple[Optional[List[dict]], Optional[str], Optional[str]]:
    """
    Returns (items, next_cursor, error_message)
    """
    url = _build_url(cursor, tags)
    headers = {**HEADERS_SHARED}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.get(url, headers=headers)

        if r.status_code == 401:
            return None, None, "UNAUTHORIZED"

        r.raise_for_status()
        data = r.json()

    except Exception as e:
        return None, None, str(e)

    # Extract items and cursor
    try:
        items = data.get("result", {}).get("data", {}).get("json", {}).get("items", [])
        next_cursor = data.get("result", {}).get("data", {}).get("json", {}).get("nextCursor")
        return items, next_cursor, None
    except Exception as e:
        return None, None, str(e)


def download_media(url: str, dest_path, api_key: str) -> Tuple[bool, Optional[str]]:
    headers = {**HEADERS_SHARED}
    # images don't need Authorization header on Civitai; but include if present
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        with httpx.Client(follow_redirects=True, timeout=60.0) as client:
            with client.stream("GET", url, headers=headers) as r:
                if r.status_code != 200:
                    return False, f"HTTP {r.status_code}"

                with open(dest_path, "wb") as fh:
                    for chunk in r.iter_bytes():
                        fh.write(chunk)

        # be polite
        time.sleep(0.1)
        return True, None

    except Exception as e:
        return False, str(e)
