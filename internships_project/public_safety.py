"""Fail closed before exporting public files. Never print matched credentials."""
import os
import re
import ipaddress
from datetime import datetime
from urllib.parse import parse_qsl, urlsplit

PUBLIC_FIELDS = {"title", "company", "location", "kind", "url", "published", "date_label",
                 "start", "start_month", "family", "logo", "categories",
                 "track", "zone", "flags", "score", "default_view"}
KINDS = {"Stage", "VIE", "Graduate", "Summer"}
FLAG = re.compile(r"(?:cible|francophone|visa-uk|lm|debut-a-confirmer|debut-avril|hors-fenetre|intake-a-verifier|"
                  r"signal|visa-refuse|reserve-licence|ultra-selectif|peu-connu|gestion-d-actifs|"
                  r"langue:[A-Za-zÀ-ÿ ]{2,20})")

SECRET = re.compile(
    rb"(?:(?<![A-Za-z0-9])sk-(?:proj-|svcacct-|ant-)?[A-Za-z0-9_-]{20,}"
    rb"|AIza[A-Za-z0-9_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}"
    rb"|github_pat_[A-Za-z0-9_]{30,}|hf_[A-Za-z0-9]{25,}"
    rb"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
)


def assert_public(payload: bytes, label: str) -> None:
    if SECRET.search(payload):
        raise ValueError(f"Publication refused: possible credential in {label}")
    for name, value in os.environ.items():
        if len(value) >= 8 and any(word in name.upper() for word in ("API_KEY", "API_TOKEN", "SECRET_KEY", "PASSWORD", "SMTP_USERNAME", "EMAIL_TO", "EMAIL_FROM")):
            if value.encode() in payload:
                raise ValueError(f"Publication refused: environment credential in {label}")


def public_job_url(value: str) -> str:
    parsed = urlsplit(value)
    host = (parsed.hostname or "").lower()
    if (parsed.scheme != "https" or parsed.username or parsed.password
            or parsed.port not in (None, 443) or not host or "." not in host
            or host in {"localhost", "metadata.google.internal"}
            or host.endswith((".local", ".internal"))
            or re.fullmatch(r"[\d.]+", host)):
        raise ValueError("Publication refused: invalid public offer URL")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("Publication refused: IP address in offer URL")
    sensitive = {"key", "api_key", "apikey", "token", "access_token", "secret", "password", "authorization", "signature"}
    if any(name.lower() in sensitive for name, _ in parse_qsl(parsed.query)):
        raise ValueError("Publication refused: credential-like offer URL parameter")
    assert_public(value.encode(), "offer URL")
    return value


def validate_health(data: dict) -> None:
    """Per-source status published for the Sources tab: names, counts, short reasons."""
    if set(data) != {"updated", "sources"} or not isinstance(data["sources"], list):
        raise ValueError("Publication refused: unexpected health fields")
    for row in data["sources"]:
        if set(row) != {"name", "status", "count", "reason"}:
            raise ValueError("Publication refused: unexpected health row")
        if row["status"] not in {"ok", "partial", "retained", "error", "cached"}:
            raise ValueError("Publication refused: invalid health status")
        if row["count"] is not None and (type(row["count"]) is not int or row["count"] < 0):
            raise ValueError("Publication refused: invalid health count")
        if not isinstance(row["name"], str) or len(row["name"]) > 120 or not isinstance(row["reason"], str) or len(row["reason"]) > 160:
            raise ValueError("Publication refused: invalid health text")


def validate_closed(data: dict) -> None:
    """Offers this site showed and their employer has closed since: address, reason, day. Nothing else."""
    if set(data) != {"updated", "offers"} or not isinstance(data["offers"], list):
        raise ValueError("Publication refused: unexpected closure fields")
    for row in data["offers"]:
        if set(row) != {"url", "reason", "since"}:
            raise ValueError("Publication refused: unexpected closure row")
        public_job_url(row["url"])
        if not isinstance(row["reason"], str) or not 0 < len(row["reason"]) <= 120:
            raise ValueError("Publication refused: invalid closure reason")
        if not re.fullmatch(r"20\d{2}-[01]\d-[0-3]\d", str(row["since"])):
            raise ValueError("Publication refused: invalid closure day")


def validate_snapshot(data: dict) -> None:
    if set(data) != {"updated", "generated", "sources", "offers"}:
        raise ValueError("Publication refused: unexpected snapshot fields")
    if set(data["sources"]) - {"partial"} != {"checked", "unavailable", "retained"}:
        raise ValueError("Publication refused: unexpected diagnostic fields")
    if any(type(value) is not int or value < 0 for value in data["sources"].values()):
        raise ValueError("Publication refused: invalid diagnostic count")
    for record in data["offers"]:
        if set(record) - {"discovered_at", "location_source", "deadline", "availability", "availability_note", "verified_at"} != PUBLIC_FIELDS:
            raise ValueError("Publication refused: unexpected offer fields")
        if record.get("availability", "open") not in {"open", "paused", "unverified"} or len(str(record.get("availability_note", ""))) > 120:
            raise ValueError("Publication refused: invalid availability")
        if record.get("verified_at") and datetime.fromisoformat(record["verified_at"]).tzinfo is None:
            raise ValueError("Publication refused: verification timestamp needs a timezone")
        if not re.fullmatch(r"(?:20\d{2}-[01]\d-[0-3]\d)?", str(record.get("deadline", ""))):
            raise ValueError("Publication refused: invalid closing date")
        for name in set(record) - {"categories", "flags", "score", "default_view"}:
            if not isinstance(record[name], str) or len(record[name]) > 2000:
                raise ValueError("Publication refused: invalid public field")
        if type(record["score"]) is not int or not 0 <= record["score"] <= 100:
            raise ValueError("Publication refused: invalid score")
        if type(record["default_view"]) is not bool:
            raise ValueError("Publication refused: invalid view flag")
        if (not isinstance(record["flags"], list) or len(record["flags"]) > 10
                or any(not isinstance(flag, str) or not FLAG.fullmatch(flag) for flag in record["flags"])):
            raise ValueError("Publication refused: invalid flags")
        public_job_url(record["url"])
        if "discovered_at" in record:
            observed = datetime.fromisoformat(record["discovered_at"])
            if observed.tzinfo is None:
                raise ValueError("Publication refused: discovery timestamp needs a timezone")
        if not isinstance(record["categories"], list) or any(value not in KINDS for value in record["categories"]):
            raise ValueError("Publication refused: invalid category")
        if record["kind"] not in KINDS:
            raise ValueError("Publication refused: invalid contract")
