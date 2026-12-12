# ticket-management-tool

A monitor for Ministry of Sound events listed on Fatsoma. It fetches events
from the Fatsoma API and turns each ticket tier into a row with its price
and availability. The goal is to spot changes and send alerts.

> **Status:** working. Fetches every page, keeps Ministry of Sound events,
> compares each run with the last snapshot and posts changes to Discord.
> Runs every 30 minutes on GitHub Actions.

## Setup

Requires Python 3.14.

```bash
cd ~/Desktop/ticket-management-tool
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python main.py                                  # one monitoring run
python main.py --dry-run                        # print changes, don't save or alert
python main.py --fixture fixtures/payload.json  # use a saved payload instead of the API
python -m unittest test_diff                    # run the tests
python parser.py                                # print the number of rows and the first row
```

The first run has nothing to compare against, so it saves a baseline to
`state/snapshot.json` and sends no alerts. Later runs report:

- new events and new tiers
- tiers going on sale or selling out
- price changes
- low stock (a tier dropping to 20 or fewer tickets left)
- tiers removed from an event that is still listed

Once a day, the first run at or after 9am UK time also posts a 💓 check-in
message, so you'll notice if the scheduled runs stop. The date of the last
one is stored in `state/last_heartbeat.txt`.

Set `DISCORD_WEBHOOK_URL` to post alerts to Discord. If it isn't set,
the alerts are printed instead.

### Scheduled runs (GitHub Actions)

`.github/workflows/monitor.yml` runs `main.py` every 30 minutes and commits
`state/` (the snapshot and the heartbeat date) back to the repo so the next run can compare against it.
Setup:

1. In Discord: Channel settings → Integrations → Webhooks → New Webhook → copy URL.
2. On GitHub: Settings → Secrets and variables → Actions → New repository
   secret named `DISCORD_WEBHOOK_URL`.
3. Actions tab → *Ticket monitor* → *Run workflow* to test it.

Example parser row:

```
{'ticket_id': '22995b5d-...', 'starts_at': '...', 'event_name': '...',
 'tier_name': 'Second Release Tickets', 'price_pence': 500, 'fee_pence': 100,
 'status': 'sold_out', 'amount_available': 0}
```

## Files

| File | Purpose |
|---|---|
| `main.py` | Entry point: fetch → parse → diff → alert → save snapshot. |
| `fetch.py` | `fetch_events()` fetches every page (following `links.next`, 2s apart) and merges them into one payload. |
| `parser.py` | Builds id → attributes lookups from `included` and flattens Ministry of Sound events into one row per ticket tier. |
| `store.py` | Loads/saves `state/snapshot.json`. |
| `diff.py` | Compares two snapshots and turns each change into an alert line. |
| `heartbeat.py` | Decides when the daily check-in is due and builds its message. |
| `notify.py` | Posts alert lines to a Discord webhook. |
| `test_diff.py` | Unit tests for the diff and message chunking. |
| `fixtures/` | Saved sample API responses for offline testing (not tracked by git). |

## Row format

Each row is one ticket tier of one event:

| Key | Description |
|---|---|
| `ticket_id` | Fatsoma ticket-option id. Unique, so use it as the key, because tier names can repeat. |
| `event_id` | Fatsoma event id |
| `event_name` | Event title |
| `starts_at` | Event start time |
| `venue` | Location name |
| `tier_name` | Ticket tier name, e.g. "Early Bird" |
| `price_pence` | Ticket price in pence (integer) |
| `fee_pence` | Booking fee in pence (integer) |
| `status` | `available` or `sold_out` |
| `amount_available` | Tickets left in this tier |

## API notes

- Endpoint: `GET https://api.fatsoma.com/v1/events` (JSON:API format).
- Events are in `data`. Related objects (ticket options, locations) are in
  `included` and linked by `{type, id}` references in each event's
  `relationships`.
- The results are paginated, 12 events per page. `fetch_events()` follows
  `links.next` until there are no more pages.
- The feed includes co-promoted events at other venues (Scala, Phonox,
  Infernos, etc.), so events are filtered by their location.

## Roadmap

- [x] Fetch events from the API
- [x] Parse events into ticket rows
- [x] Filter to Ministry of Sound events by venue
- [x] Follow pagination to fetch every page
- [x] Store snapshots and compare each run to the last (new events, price
      changes, sell-outs)
- [x] Alerts via Discord webhook
- [x] Scheduled runs via GitHub Actions (state committed back to the repo)
- [x] Keep the polling rate polite (2s between pages, every 30 minutes)
- [ ] Check TicketSwap's resale price cap and Fatsoma's transfer terms
