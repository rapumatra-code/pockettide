"""Local watchlist: a plain JSON list of CoinGecko ids on the user's device."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_PATH = Path.home() / ".config" / "pockettide" / "watchlist.json"


def load(path=DEFAULT_PATH):
    path = Path(path)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text())
    except (ValueError, OSError):
        return []
    ids = data.get("coins", []) if isinstance(data, dict) else data
    return [str(i) for i in ids] if isinstance(ids, list) else []


def save(ids, path=DEFAULT_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = list(dict.fromkeys(str(i).strip().lower() for i in ids if str(i).strip()))
    path.write_text(json.dumps({"coins": cleaned}, indent=2) + "\n")
    return cleaned


def add(coin_id, path=DEFAULT_PATH):
    return save(load(path) + [coin_id], path)


def remove(coin_id, path=DEFAULT_PATH):
    return save([i for i in load(path) if i != coin_id.strip().lower()], path)
