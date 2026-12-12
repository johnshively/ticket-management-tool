"""Compare two snapshots and describe what changed."""

LOW_STOCK_THRESHOLD = 20


def diff_snapshots(old, new):
    """Compare {ticket_id: row} dicts and return a list of change dicts.

    Each change has a "kind" and the "row" it is about (plus "old" for
    changes that compare two values).
    """
    changes = []

    old_event_ids = {row["event_id"] for row in old.values()}
    announced_events = set()

    for ticket_id, row in new.items():
        before = old.get(ticket_id)

        if before is None:
            if row["event_id"] not in old_event_ids:
                # Report a brand new event once, not once per tier
                if row["event_id"] not in announced_events:
                    announced_events.add(row["event_id"])
                    changes.append({"kind": "new_event", "row": row})
            else:
                changes.append({"kind": "new_tier", "row": row})
            continue

        if before["status"] != row["status"]:
            if row["status"] == "sold_out":
                changes.append({"kind": "sold_out", "row": row, "old": before})
            elif row["status"] == "available":
                changes.append({"kind": "on_sale", "row": row, "old": before})
            else:
                changes.append({"kind": "status_change", "row": row, "old": before})

        if before["price_pence"] != row["price_pence"]:
            changes.append({"kind": "price_change", "row": row, "old": before})

        if (
            row["status"] == "available"
            and before["amount_available"] > LOW_STOCK_THRESHOLD
            and 0 < row["amount_available"] <= LOW_STOCK_THRESHOLD
        ):
            changes.append({"kind": "low_stock", "row": row, "old": before})

    for ticket_id, before in old.items():
        # Tiers disappear from the feed when an event ends, so only report
        # removals for events that are still listed.
        if ticket_id not in new and any(r["event_id"] == before["event_id"] for r in new.values()):
            changes.append({"kind": "tier_removed", "row": before})

    return changes


def pounds(pence):
    return f"£{pence / 100:.2f}"


def describe(change):
    """Turn a change dict into one line of text for an alert."""
    row = change["row"]
    old = change.get("old")
    tier = f"{row['tier_name']} ({pounds(row['price_pence'])} + {pounds(row['fee_pence'])} fee)"
    event = row["event_name"].strip()

    match change["kind"]:
        case "new_event":
            return f"🆕 New event: {event} — starts {row['starts_at']}"
        case "new_tier":
            return f"➕ New tier on {event}: {tier}, status {row['status']}"
        case "on_sale":
            return f"✅ On sale: {event} — {tier}, {row['amount_available']} left"
        case "sold_out":
            return f"❌ Sold out: {event} — {row['tier_name']}"
        case "price_change":
            return (f"💷 Price change: {event} — {row['tier_name']} "
                    f"{pounds(old['price_pence'])} → {pounds(row['price_pence'])}")
        case "low_stock":
            return f"⚠️ Low stock: {event} — {row['tier_name']}, {row['amount_available']} left"
        case "tier_removed":
            return f"➖ Tier removed: {event} — {row['tier_name']}"
        case _:
            return f"ℹ️ {event} — {row['tier_name']}: {old['status']} → {row['status']}"
