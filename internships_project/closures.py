"""Offers that left the radar: did the employer close them?

The radar stops showing an offer once its employer has closed or removed it, without a word.
Whoever kept that offer to prepare an application needs to hear it. So for two months after an
offer leaves, its address is asked again, a few per collection, and the closed ones are published
in closed.json: address, reason, first day it was seen closed.

An offer is only called closed when two readings, hours apart, agree: a page can fail once.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlparse

from . import open_check
from .offer_state import History, _moment

VERSION = 2       # raised when the reading improves: every departed offer is asked about again
WATCH_DAYS = 60
ASKED_PER_RUN = 12
ASKED_PER_SITE = 3
CONFIRM_AFTER = timedelta(hours=2)   # second reading of an offer found closed
ASK_AGAIN = timedelta(hours=20)      # an offer still open, or that could not be read
_NOT_READ = re.compile(r"(?:^|\.)(?:jobteaser|the-trackr|linkedin)\.com$")  # their terms rule out automated reading


def _load(path: Path) -> dict[str, dict]:
    """What earlier runs learnt: {address: {state, reason, since, confirmed, ask_at}}."""
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["version"] != VERSION:
            return {}
        return {url: row for url, row in saved["offers"].items()
                if row["state"] in {"open", "closed", "paused", "unknown"} and (row["confirmed"] or _moment(row["ask_at"]))
                and (row["state"] != "closed" or _moment(row["since"]))}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def _learn(before: dict | None, answer: "open_check.Check", now) -> dict:
    """What is known of an offer after one more answer."""
    stamp = now.isoformat(timespec="seconds")
    suspected = bool(before) and before["state"] == "closed"
    if answer.state == "closed":
        return {"state": "closed", "reason": answer.reason, "since": before["since"] if suspected else stamp,
                "confirmed": suspected, "ask_at": (now + CONFIRM_AFTER).isoformat(timespec="seconds")}
    later = (now + ASK_AGAIN).isoformat(timespec="seconds")
    if answer.state == "unknown" and suspected:
        return {**before, "ask_at": later}  # not read this time: neither confirmed nor denied
    return {"state": answer.state, "reason": answer.reason, "since": "", "confirmed": False, "ask_at": later}


def _next(left: dict[str, str], known: dict[str, dict], now) -> list[str]:
    """Closures to confirm first, then offers never asked about, the latest to leave first."""
    due = [url for url in left if url not in known
           or not known[url]["confirmed"] and _moment(known[url]["ask_at"]) <= now]
    due.sort(key=lambda url: _moment(left[url]), reverse=True)
    due.sort(key=lambda url: 1 if url not in known else 0 if known[url]["state"] == "closed" else 2)
    chosen, sites = [], Counter()
    for url in due:
        site = urlparse(url).hostname or ""
        if len(chosen) < ASKED_PER_RUN and sites[site] < ASKED_PER_SITE:
            sites[site] += 1
            chosen.append(url)
    return chosen


def follow(history: History, published: set[str], path: Path, ask=None) -> tuple[list[dict], dict]:
    """Ask about the offers that left; return the closed ones and this run's figures for the log.

    ask: addresses -> {address: open_check.Check}, or None to report only what is already known.
    """
    now = history.now
    left = {url: last for url, (_, last) in history.urls.items()
            if url not in published and now - _moment(last) <= timedelta(days=WATCH_DAYS)
            and not _NOT_READ.search(urlparse(url).hostname or "")}
    known = {url: row for url, row in _load(path).items() if url in left}  # back on the site: no longer closed
    answers = ask(_next(left, known, now)) if ask else {}
    if ask:
        for url, answer in answers.items():
            known[url] = _learn(known.get(url), answer, now)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"version": VERSION, "offers": known}, ensure_ascii=False), encoding="utf-8")
    closed = [{"url": url, "reason": row["reason"] or open_check.CLOSED, "since": row["since"][:10]}
              for url, row in sorted(known.items()) if row["state"] == "closed" and row["confirmed"]]
    return closed, {"left": len(left), "asked": len(answers), "closed": len(closed), "known": dict(Counter(
        " · ".join(filter(None, (urlparse(url).hostname, row["state"], row["reason"]))) for url, row in known.items()))}
