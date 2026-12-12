VENUE_NAME = "Ministry of Sound"


def build_lookup(payload, item_type):
    """Map id -> attributes for every object of one type in `included`."""
    lookup = {}
    for item in payload.get("included", []):
        if item["type"] == item_type:
            lookup[item["id"]] = item["attributes"]
    return lookup


def get_venue_name(event, location_lookup):
    ref = event.get("relationships", {}).get("location", {}).get("data")
    if not ref:
        return None
    location = location_lookup.get(ref["id"]) or {}
    return location.get("name")


def parse_events(payload, venue_name=VENUE_NAME):
    """Flatten events into one row per ticket tier.

    Only events whose location name matches `venue_name` are kept.
    Pass venue_name=None to keep every event.
    """
    rows = []

    ticket_lookup = build_lookup(payload, "ticket-options")
    location_lookup = build_lookup(payload, "locations")

    for event in payload.get("data", []):
        venue = get_venue_name(event, location_lookup)
        if venue_name and venue != venue_name:
            continue

        attrs = event["attributes"]
        ticket_refs = event.get("relationships", {}).get("ticket-options", {}).get("data") or []

        for ref in ticket_refs:
            ticket = ticket_lookup.get(ref["id"])
            if ticket is None:
                continue
            rows.append({
                "ticket_id": ref["id"],
                "event_id": event["id"],
                "event_name": attrs["name"],
                "starts_at": attrs["starts-at"],
                "venue": venue,
                "tier_name": ticket["name"],
                "price_pence": ticket["price-sub-unit"],
                "fee_pence": ticket["transaction-fee-sub-unit"],
                "status": ticket["on-sale-status"],
                "amount_available": ticket["amount-available"],
            })
    return rows


if __name__ == "__main__":
    from fetch import fetch_events

    rows = parse_events(fetch_events())
    print(len(rows))
    if rows:
        print(rows[0])
