import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Optional

CONFIG_FILE = Path(__file__).parent / "config.json"

DEFAULT_CONFIG = {
    "api_key": "",
    "download_path": "generations"
}


def load_config():
    if not CONFIG_FILE.exists():
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = DEFAULT_CONFIG.copy()

    # Ensure fields exist
    for k, v in DEFAULT_CONFIG.items():
        if k not in data:
            data[k] = v

    return data


def save_config(config: dict):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)


def ensure_data_paths(download_path: str):
    # Create data and media directories
    base = Path(download_path)
    data_dir = base / "data"
    media_dir = base / "media"
    data_dir.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    return data_dir, media_dir


def generation_filepath(base_path: str, created_at: str, gen_id: str):
    # created_at is expected to be ISO date string; use first 10 chars: YYYY-MM-DD
    date = created_at[:10]
    p = Path(base_path) / "data" / date
    p.mkdir(parents=True, exist_ok=True)
    return p / f"{gen_id}.json"


def media_filepath(base_path: str, date: str, gen_id: str, seed: int, media_id: str):
    ext = "" if "." in media_id else ".jpeg"
    filename = f"{gen_id}_{seed}_{media_id}{ext}"
    p = Path(base_path) / "media" / date
    p.mkdir(parents=True, exist_ok=True)
    return p / filename


def get_saved_generation_ids(base_path: str) -> List[str]:
    """
    Scan the data directory and return all saved generation IDs.
    """
    data_dir = Path(base_path) / "data"
    if not data_dir.exists():
        return []
    
    gen_ids = []
    for json_file in data_dir.rglob("*.json"):
        # filename is {gen_id}.json
        gen_ids.append(json_file.stem)
    return gen_ids


def get_oldest_saved_generation_id(base_path: str) -> Optional[str]:
    """
    Return the oldest saved generation ID by checking createdAt timestamps.
    """
    data_dir = Path(base_path) / "data"
    if not data_dir.exists():
        return None
    
    oldest_time = None
    oldest_id = None
    
    for json_file in data_dir.rglob("*.json"):
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            created_at = data.get("createdAt", "")
            if created_at:
                if oldest_time is None or created_at < oldest_time:
                    oldest_time = created_at
                    oldest_id = data.get("id")
        except Exception:
            continue
    
    return oldest_id


def generation_exists(base_path: str, gen_id: str) -> bool:
    """
    Check if a generation JSON already exists.
    """
    data_dir = Path(base_path) / "data"
    if not data_dir.exists():
        return False
    # Search all date folders
    for json_file in data_dir.rglob(f"{gen_id}.json"):
        return True
    return False


def is_within_days(created_at: str, days: int = 30) -> bool:
    """
    Check if a createdAt timestamp is within the last N days.
    """
    try:
        gen_time = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        cutoff = datetime.now(gen_time.tzinfo) - timedelta(days=days)
        return gen_time >= cutoff
    except Exception:
        return True  # If we can't parse, include it
