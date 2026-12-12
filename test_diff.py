import unittest

from diff import describe, diff_snapshots
from notify import chunk_lines
from datetime import datetime
from heartbeat import UK, heartbeat_due, heartbeat_message


def row(ticket_id="t1", event_id="e1", **overrides):
    base = {
        "ticket_id": ticket_id,
        "event_id": event_id,
        "event_name": "Milkshake",
        "starts_at": "2026-12-15T22:00:00Z",
        "venue": "Ministry of Sound",
        "tier_name": "Early Bird",
        "price_pence": 500,
        "fee_pence": 100,
        "status": "available",
        "amount_available": 100,
    }
    base.update(overrides)
    return base


def as_snapshot(*rows):
    return {r["ticket_id"]: r for r in rows}


def kinds(old, new):
    return [c["kind"] for c in diff_snapshots(old, new)]


class DiffTests(unittest.TestCase):
    def test_no_change(self):
        snap = as_snapshot(row())
        self.assertEqual(kinds(snap, snap), [])

    def test_new_event_reported_once(self):
        old = as_snapshot(row())
        new = as_snapshot(row(), row("t2", "e2"), row("t3", "e2"))
        self.assertEqual(kinds(old, new), ["new_event"])

    def test_new_tier_on_existing_event(self):
        old = as_snapshot(row())
        new = as_snapshot(row(), row("t2"))
        self.assertEqual(kinds(old, new), ["new_tier"])

    def test_sold_out_and_on_sale(self):
        self.assertEqual(kinds(as_snapshot(row()), as_snapshot(row(status="sold_out"))), ["sold_out"])
        self.assertEqual(kinds(as_snapshot(row(status="sold_out")), as_snapshot(row())), ["on_sale"])

    def test_price_change(self):
        changes = diff_snapshots(as_snapshot(row()), as_snapshot(row(price_pence=700)))
        self.assertEqual([c["kind"] for c in changes], ["price_change"])
        self.assertIn("£5.00 → £7.00", describe(changes[0]))

    def test_low_stock_only_when_crossing_threshold(self):
        self.assertEqual(kinds(as_snapshot(row()), as_snapshot(row(amount_available=10))), ["low_stock"])
        self.assertEqual(kinds(as_snapshot(row(amount_available=15)), as_snapshot(row(amount_available=10))), [])

    def test_tier_removed_but_not_when_event_ended(self):
        old = as_snapshot(row(), row("t2"))
        self.assertEqual(kinds(old, as_snapshot(row())), ["tier_removed"])
        self.assertEqual(kinds(old, {}), [])


class ChunkTests(unittest.TestCase):
    def test_chunks_fit_limit(self):
        chunks = chunk_lines(["x" * 30] * 10, limit=100)
        self.assertTrue(all(len(c) <= 100 for c in chunks))
        self.assertEqual("\n".join(chunks).count("x"), 300)


class HeartbeatTests(unittest.TestCase):
    def test_due_after_nine_once_per_day(self):
        morning = datetime(2026, 12, 13, 9, 5, tzinfo=UK)
        self.assertTrue(heartbeat_due(None, morning))
        self.assertTrue(heartbeat_due("2026-12-12", morning))
        self.assertFalse(heartbeat_due("2026-12-13", morning))

    def test_not_due_before_nine(self):
        self.assertFalse(heartbeat_due("2026-12-12", datetime(2026, 12, 13, 8, 59, tzinfo=UK)))

    def test_message_counts(self):
        msg = heartbeat_message([row(), row("t2"), row("t3", "e2", status="sold_out")])
        self.assertIn("2 events, 3 ticket tiers (2 on sale)", msg)


if __name__ == "__main__":
    unittest.main()
