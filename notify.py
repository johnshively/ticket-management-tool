"""Send alert messages to a Discord channel via webhook."""
import os

import requests

DISCORD_LIMIT = 2000  # Discord rejects messages longer than this


def chunk_lines(lines, limit=DISCORD_LIMIT):
    """Group lines into messages that each fit under Discord's length limit."""
    chunks, current = [], ""
    for line in lines:
        line = line[:limit]
        if current and len(current) + 1 + len(line) > limit:
            chunks.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        chunks.append(current)
    return chunks


def send_alerts(lines):
    """Post lines to Discord. Prints them instead if no webhook is configured."""
    if not lines:
        return
    webhook = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook:
        print("DISCORD_WEBHOOK_URL not set, printing alerts instead:")
        print("\n".join(lines))
        return
    for chunk in chunk_lines(lines):
        r = requests.post(webhook, json={"content": chunk}, timeout=10)
        r.raise_for_status()
