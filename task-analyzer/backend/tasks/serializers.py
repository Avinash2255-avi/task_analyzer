"""Lightweight helpers to normalise/validate incoming task data.

This intentionally does not use DRF to keep dependencies minimal.
"""
from datetime import datetime, date

DEFAULT_IMPORTANCE = 5
DEFAULT_ESTIMATED_HOURS = 1

def parse_date(value):
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%d-%m-%Y"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
    return None

def normalise_task(raw, fallback_id):
    """Return a safe task dict with sensible defaults.

    raw: dict from request JSON
    fallback_id: int used when no explicit id is provided
    """
    data = dict(raw or {})
    task_id = data.get("id", fallback_id)

    importance = data.get("importance", DEFAULT_IMPORTANCE)
    try:
        importance = int(importance)
    except (TypeError, ValueError):
        importance = DEFAULT_IMPORTANCE
    importance = max(1, min(10, importance))

    estimated_hours = data.get("estimated_hours", DEFAULT_ESTIMATED_HOURS)
    try:
        estimated_hours = int(estimated_hours)
    except (TypeError, ValueError):
        estimated_hours = DEFAULT_ESTIMATED_HOURS
    if estimated_hours <= 0:
        estimated_hours = DEFAULT_ESTIMATED_HOURS

    deps = data.get("dependencies", [])
    if not isinstance(deps, list):
        deps = []
    safe_deps = []
    for d in deps:
        try:
            safe_deps.append(int(d))
        except (TypeError, ValueError):
            continue

    return {
        "id": int(task_id),
        "title": data.get("title") or f"Task {task_id}",
        "due_date": parse_date(data.get("due_date")),
        "importance": importance,
        "estimated_hours": estimated_hours,
        "dependencies": safe_deps,
    }
