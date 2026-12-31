"""Strict boundary for untrusted JSON. Never include supplied values in errors."""

import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

LIMIT = 4 * 1024 * 1024
SECOND = 1_000_000
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
IDENT = r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,79}"
LABEL = r"[a-zA-Z_][a-zA-Z0-9_]*"
STAMP = (r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
         r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
Span = tuple[int, int]


class Invalid(ValueError):
    """A validation failure whose message can safely go to stderr."""


def require(condition, reason="invalid field or type"):
    if not condition:
        raise Invalid(reason)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def reject_number(_):
    raise Invalid("unsupported JSON number")


def read(path):
    try:
        file = Path(path)
        require(file.is_file(), "expected a regular file")
        with file.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        require(len(data) <= LIMIT, "file exceeds 4 MiB")
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                          parse_constant=reject_number, parse_float=reject_number)
    except Invalid:
        raise
    except (ValueError, OSError, RecursionError, OverflowError):
        raise Invalid("cannot read UTF-8 JSON") from None


def fields(obj, mandatory, optional=""):
    required = set(mandatory.split())
    require(type(obj) is dict and required <= obj.keys() <= required | set(optional.split()),
            "missing or unknown field")


def items(value, limit, minimum=0):
    require(type(value) is list and minimum <= len(value) <= limit, "invalid list or size")
    return value


def string(value, pattern=None):
    require(type(value) is str and len(value) <= 256
            and not re.search(r"[\x00-\x1f\x7f\ud800-\udfff]", value), "invalid string")
    if pattern:
        require(re.fullmatch(pattern, value), "invalid identifier or format")
    return value


def instant(value):
    string(value, STAMP)
    require(not value.endswith("-00:00"), "unknown UTC offset")
    try:
        delta = datetime.fromisoformat(value) - EPOCH
        # Check UTC range, including overflows after offset conversion.
        EPOCH + delta
    except (ValueError, OverflowError):
        raise Invalid("invalid timestamp") from None
    return (delta.days * 86400 + delta.seconds) * SECOND + delta.microseconds


def utc(t):
    return (EPOCH + timedelta(microseconds=t)).isoformat().replace("+00:00", "Z")


def interval(row):
    a, b = instant(row["startsAt"]), instant(row["endsAt"])
    require(a < b, "expected startsAt before endsAt")
    return a, b


def budget(value):
    require(type(value) is int and 0 <= value <= 31 * 86400, "invalid budget")
    return value * SECOND


@dataclass(frozen=True)
class Alert:
    labels: dict[str, str]
    total: int
    continuous: int


@dataclass(frozen=True)
class Group:
    members: tuple[str, ...]
    minimum: int


@dataclass(frozen=True)
class Policy:
    horizon: Span
    alerts: dict[str, Alert]
    groups: dict[str, Group]
    approvals: dict[tuple[str, str], list[Span]]


def policy(obj):
    fields(obj, "version startsAt endsAt alerts groups approvals")
    require(type(obj["version"]) is int and obj["version"] == 1, "unsupported policy version")
    horizon = interval(obj)
    require(horizon[1] - horizon[0] <= 31 * 86400 * SECOND, "horizon exceeds 31 days")
    alerts, groups, approvals = {}, {}, {}
    seen = set()
    for row in items(obj["alerts"], 500, 1):
        fields(row, "id labels maxTotalSeconds maxContinuousSeconds")
        key = string(row["id"], IDENT)
        labels = row["labels"]
        require(type(labels) is dict and 1 <= len(labels) <= 64 and labels.get("alertname"),
                "missing alertname or invalid labels")
        # Empty and absent labels have identical matching semantics.
        normalized = {string(k, LABEL): string(v) for k, v in labels.items()}
        identity = tuple(sorted((k, v) for k, v in normalized.items() if v))
        require(key not in alerts and identity not in seen, "duplicate alert or label set")
        seen.add(identity)
        alerts[key] = Alert(normalized, budget(row["maxTotalSeconds"]),
                            budget(row["maxContinuousSeconds"]))
    for row in items(obj["groups"], 100):
        fields(row, "id members minUnsilenced")
        key = string(row["id"], IDENT)
        members = tuple(sorted(string(k, IDENT) for k in items(row["members"], 500, 1)))
        minimum = row["minUnsilenced"]
        require(key not in groups and len(set(members)) == len(members)
                and set(members) <= alerts.keys() and type(minimum) is int
                and 1 <= minimum <= len(members), "invalid group")
        groups[key] = Group(members, minimum)
    for row in items(obj["approvals"], 5000):
        fields(row, "alert silence ticket startsAt endsAt")
        key = string(row["alert"], IDENT)
        sid = string(row["silence"], IDENT)
        string(row["ticket"], IDENT)
        require(key in alerts, "unknown alert in approval")
        approvals.setdefault((key, sid), []).append(interval(row))
    return Policy(horizon, alerts, groups, approvals)


@dataclass(frozen=True)
class Matcher:
    name: str
    value: str
    equal: bool
    regex: bool

    def matches(self, labels):
        actual = labels.get(self.name, "")
        if self.regex:
            # Restricted RE2 language. No user expression is executed.
            hit = any(actual.startswith(v[:-2]) if v.endswith(".*") else actual == v
                      for v in self.value.split("|"))
        else:
            hit = actual == self.value
        return hit == self.equal


def matcher(row):
    fields(row, "name value isRegex", "isEqual")
    name = string(row["name"], LABEL)
    value = string(row["value"])
    equal, regex = row.get("isEqual", True), row["isRegex"]
    require(type(equal) is bool and type(regex) is bool, "invalid matcher flags")
    if regex:
        require(all(re.fullmatch(r"[A-Za-z0-9_:/ -]*(?:\.\*)?", v)
                    for v in value.split("|")) and value.count("|") <= 15,
                "unsupported regex, see docs/SCHEMA.md")
    return Matcher(name, value, equal, regex)


@dataclass(frozen=True)
class Silence:
    span: Span
    matchers: tuple[Matcher, ...]


def silences(obj):
    result = {}
    for row in items(obj, 2000):
        fields(row, "id startsAt endsAt matchers", "comment createdBy updatedAt status annotations")
        key = string(row["id"], IDENT)
        require(key not in result, "duplicate silence id")
        matchers = tuple(matcher(m) for m in items(row["matchers"], 32, 1))
        result[key] = Silence(interval(row), matchers)
    return result
