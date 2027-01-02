"""What the radar knows of a published offer over time.

- When it first saw the vacancy. An employer can publish the same vacancy at two addresses
  (BNP Paribas has two public sites), or a source can go quiet for a few hours: neither
  makes an old offer new again.
- Whether the employer still takes applications, and since when that is confirmed.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import internships as jobs

IDENTITY_DAYS = 45   # the same vacancy back at another address within this time is not a new offer
HISTORY_DAYS = 200   # an address not seen for longer is forgotten
CONFIRMED_HOURS = 36  # a reading older than this no longer proves that an offer is open


def identity(record: dict) -> str:
    """The same vacancy at two addresses has the same identity; the next intake does not."""
    return "|".join((jobs._canonical_company(record["company"]), jobs._canonical_title(record["title"]),
                     jobs._normalized_offer_text(record["location"]), record.get("start_month") or ""))


def _moment(value: object) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


class History:
    """First and last sightings, by address and by identity. Lives in the collection cache."""

    def __init__(self, now: datetime):
        self.now = now
        self.urls: dict[str, list[str]] = {}
        self.keys: dict[str, list[str]] = {}

    def _keep(self, table: dict[str, list[str]], name: str, first: str, last: str) -> None:
        known = table.get(name)
        if known:
            first, last = min(known[0], first, key=_order), max(known[1], last, key=_order)
        table[name] = [first, last]

    @classmethod
    def load(cls, path: Path, published: list[dict], now: datetime) -> "History":
        """From the cache file (its first version held addresses only) and the offers now online."""
        history = cls(now)
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        if isinstance(saved, dict) and saved.get("version") == 2:
            for table, rows in ((history.urls, saved.get("urls")), (history.keys, saved.get("keys"))):
                for name, stamps in (rows if isinstance(rows, dict) else {}).items():
                    if isinstance(stamps, list) and len(stamps) == 2 and all(map(_moment, stamps)):
                        history._keep(table, name, *stamps)
        elif isinstance(saved, dict):
            for name, stamp in saved.items():
                if _moment(stamp):
                    history._keep(history.urls, name, stamp, stamp)
        for record in published:
            stamp = record.get("discovered_at")
            if not _moment(stamp) or not isinstance(record.get("url"), str):
                continue
            history._keep(history.urls, record["url"], stamp, now.isoformat(timespec="seconds"))
            try:
                history._keep(history.keys, identity(record), stamp, now.isoformat(timespec="seconds"))
            except (KeyError, TypeError, AttributeError):
                continue
        return history

    def first_seen(self, record: dict) -> str:
        """When this vacancy was first published here, at this address or at another one recently."""
        found = [self.urls[record["url"]][0]] if record["url"] in self.urls else []
        same = self.keys.get(identity(record))
        if same and self.now - _moment(same[1]) <= timedelta(days=IDENTITY_DAYS):
            found.append(same[0])
        return min(found, key=_order) if found else self.now.isoformat(timespec="seconds")

    def remember(self, records: list[dict]) -> None:
        stamp = self.now.isoformat(timespec="seconds")
        for record in records:
            self._keep(self.urls, record["url"], record["discovered_at"], stamp)
            self._keep(self.keys, identity(record), record["discovered_at"], stamp)

    def save(self, path: Path) -> None:
        oldest = self.now - timedelta(days=HISTORY_DAYS)
        kept = {name: {key: stamps for key, stamps in table.items() if _moment(stamps[1]) >= oldest}
                for name, table in (("urls", self.urls), ("keys", self.keys))}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"version": 2, **kept}, ensure_ascii=False), encoding="utf-8")


def _order(stamp: str) -> datetime:
    return _moment(stamp) or datetime.max.replace(tzinfo=timezone.utc)


def _note(reason: str, portal: str) -> str:
    """Why an offer could not be confirmed, in words that help him decide what to do."""
    if portal == "unknown":
        return "Le portail de candidature n’a pas répondu au radar"
    if "anti-robot" in reason:
        return "Le site demande de prouver qu’on est humain : le radar ne peut pas le relire"
    if re.search(r"maintenance|\b50[0-4]\b", reason):
        return "Le site de l’employeur est en maintenance"
    return "Le radar n’a pas pu relire le site de l’employeur"


def availability(job: "jobs.Opportunity", confirmation: tuple[str, str] | None, now: datetime) -> dict[str, str]:
    """open, paused (the employer has shut its site until a date) or unverified, with the last confirmation."""
    stamp, reason = confirmation or ("", "")
    confirmed = _moment(stamp) if stamp else None
    verified = confirmed.astimezone(timezone.utc).isoformat(timespec="seconds") if confirmed else ""
    closed = re.search(r"fermé par l['’]employeur jusqu['’]au ([^.;]{3,30}?) inclus", reason)
    if closed:
        return {"availability": "paused", "availability_note": f"Site de recrutement fermé jusqu’au {closed[1]}", "verified_at": verified}
    if confirmed and now - confirmed <= timedelta(hours=CONFIRMED_HOURS):
        return {"availability": "open", "availability_note": "", "verified_at": verified}
    return {"availability": "unverified", "availability_note": _note(reason, job.application), "verified_at": verified}


def can_apply(record: dict, now: datetime) -> bool:
    """Is it worth his time today: confirmed open, or kept open by a closing date the employer announced?"""
    if record["availability"] == "open":
        return True
    return record["availability"] == "unverified" and bool(record.get("deadline")) and record["deadline"] >= now.date().isoformat()
