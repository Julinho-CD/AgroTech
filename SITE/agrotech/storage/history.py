from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from agrotech.config import settings
from agrotech.db.postgres import connect
from agrotech.db.repositories import list_recent_interactions


_lock = Lock()


def _load(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or settings.history_path
    if not target.exists():
        return []
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def list_interactions() -> list[dict[str, Any]]:
    try:
        with connect() as conn:
            return list_recent_interactions(conn)
    except Exception:
        pass
    return _load()


def append_interaction(user_key: str, question: str, result: dict[str, Any]) -> None:
    target = settings.history_path
    target.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "user_key": user_key,
        "question": question,
        "answer": result.get("answer", ""),
        "sources": result.get("sources", []),
        "metrics": result.get("metrics", {}),
        "filters": result.get("filters", {}),
    }

    with _lock:
        history = _load(target)
        history.append(entry)
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, target)
