"""Save and load the last snapshot of ticket rows as a JSON file.

The file lives in state/ and is committed back to the repo by the GitHub
Actions workflow, so each scheduled run can compare against the previous one.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

SNAPSHOT_PATH = Path(__file__).parent / "state" / "snapshot.json"


def load_snapshot(path=SNAPSHOT_PATH):
    """Return {ticket_id: row} from the last run, or None if there is no snapshot yet."""
    if not path.exists():
        return None
    with path.open() as f:
        saved = json.load(f)
    return {row["ticket_id"]: row for row in saved["rows"]}


def save_snapshot(rows, path=SNAPSHOT_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    saved = {
        "taken_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        # sorted so the git diff between runs only shows real changes
        "rows": sorted(rows, key=lambda r: (r["starts_at"], r["ticket_id"])),
    }
    with path.open("w") as f:
        json.dump(saved, f, indent=2, ensure_ascii=False)
        f.write("\n")


HEARTBEAT_PATH = Path(__file__).parent / "state" / "last_heartbeat.txt"


def load_last_heartbeat(path=HEARTBEAT_PATH):
    """Return the date (YYYY-MM-DD) of the last heartbeat, or None."""
    if not path.exists():
        return None
    return path.read_text().strip() or None


def save_last_heartbeat(date_str, path=HEARTBEAT_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(date_str + "\n")
