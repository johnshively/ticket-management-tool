"""Run one monitoring pass: fetch, parse, compare to last run, alert, save."""
import argparse
import json
from pathlib import Path

from diff import describe, diff_snapshots
from fetch import fetch_events
from notify import send_alerts
from parser import parse_events
from store import load_snapshot, save_snapshot


def main():
    ap = argparse.ArgumentParser(description="Monitor Ministry of Sound tickets on Fatsoma.")
    ap.add_argument("--fixture", type=Path, help="read a saved payload instead of calling the API")
    ap.add_argument("--dry-run", action="store_true", help="print alerts and don't save the snapshot")
    args = ap.parse_args()

    if args.fixture:
        payload = json.loads(args.fixture.read_text())
    else:
        payload = fetch_events()

    rows = parse_events(payload)
    new = {row["ticket_id"]: row for row in rows}
    old = load_snapshot()

    if old is None:
        # First run: nothing to compare against, so just record a baseline
        # instead of alerting on every tier.
        print(f"No previous snapshot. Saving baseline of {len(rows)} ticket tiers.")
        lines = []
    else:
        lines = [describe(c) for c in diff_snapshots(old, new)]
        print(f"{len(rows)} ticket tiers, {len(lines)} changes.")

    if args.dry_run:
        print("\n".join(lines))
        return

    send_alerts(lines)
    save_snapshot(rows)


if __name__ == "__main__":
    main()
