"""POC policy for explicit civil dates and named or offset instants. No guessed timezone."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from agreement_logic import permit


@dataclass(frozen=True)
class Stamp:
    literal: str
    zone: str | None
    offset: timedelta | None
    instant: datetime | None
    precision: str

    def display(self, target):
        return (
            self.literal
            if self.instant is None
            else self.instant.astimezone(ZoneInfo(target)).isoformat()
        )


def normalize(literal, zone=None):
    """Only translate a fully resolved instant. Missing years stay missing."""
    if re.fullmatch(r"--\d\d-\d\d", literal):
        date.fromisoformat("2000" + literal[1:])
        return Stamp(literal, zone, None, None, "month-day")
    if re.fullmatch(r"\d{4}-\d\d-\d\d", literal):
        date.fromisoformat(literal)
        return Stamp(literal, zone, None, None, "day")
    if not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d{1,6})?)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?",
        literal,
    ):
        raise ValueError("needs interpretation")
    local = datetime.fromisoformat(literal)
    wall = local.replace(tzinfo=None)
    if zone:
        tz = ZoneInfo(zone)
        candidates = set()
        for fold in (0, 1):
            trial = wall.replace(tzinfo=tz, fold=fold)
            utc = trial.astimezone(UTC)
            if utc.astimezone(tz).replace(tzinfo=None) != wall:
                continue
            if local.tzinfo is None or local.utcoffset() == trial.utcoffset():
                candidates.add(utc)
        if len(candidates) != 1:
            raise ValueError("ambiguous, nonexistent or inconsistent local time")
        value = candidates.pop()
        offset = value.astimezone(tz).utcoffset()
    elif local.tzinfo is not None:
        value = local.astimezone(UTC)
        offset = local.utcoffset()
    else:
        return Stamp(literal, None, None, None, "floating")
    return Stamp(literal, zone, offset, value, "instant")


@dataclass(frozen=True)
class Report:
    event: str
    role: str
    origin: str
    stamp: Stamp
    radius: timedelta
    recorded: datetime
    place: str = ""

    def __post_init__(self):
        if self.radius < timedelta(0) or self.recorded.utcoffset() is None:
            raise ValueError("invalid interval or report time")


@dataclass(frozen=True)
class Decision:
    timing: str
    location: str
    estimate: datetime | None = None
    spread: timedelta | None = None


def reconcile(reports, epsilon, cut):
    """Compare active observations for one explicit event role. Never mutate source values."""
    if epsilon < timedelta(0) or cut.utcoffset() is None:
        raise ValueError("invalid tolerance or cutoff")
    visible = [r for r in reports if r.recorded <= cut]
    if not visible:
        return Decision("unknown", "unknown")
    if len({(r.event, r.role) for r in visible}) != 1 or not all(
        r.event and r.role for r in visible
    ):
        return Decision("separate", "separate")
    places = {r.place for r in visible if r.place}
    location = "conflict" if len(places) > 1 else "stated" if places else "unknown"
    if any(not r.origin or r.stamp.instant is None for r in visible):
        return Decision("unresolved", location)
    by_origin = {}
    for r in visible:
        value = (r.stamp.instant, r.radius)
        if by_origin.setdefault(r.origin, value) != value:
            return Decision("check_revision", location)
    if len(by_origin) < 2:
        return Decision("one_origin", location)
    values = list(by_origin.values())
    times = [t for t, _ in values]
    span = max(times) - min(times)
    if not span:
        return Decision("same_instant", location, times[0], span)
    lo = max(t - radius for t, radius in values)
    hi = min(t + radius for t, radius in values)
    if lo > hi:
        return Decision("conflict", location, None, span)
    unit = timedelta(microseconds=1)
    origin_time = min(times)
    measurements = [
        {"value": (t - origin_time) // unit, "radius": radius // unit, "origin": source}
        for source, (t, radius) in by_origin.items()
    ]
    if not permit(epsilon // unit, measurements):
        return Decision("review", location, None, span)
    avg = origin_time + sum((t - origin_time for t in times), timedelta(0)) / len(times)
    if not lo <= avg <= hi:
        return Decision("review", location, None, span)
    return Decision("approximate", location, avg, span)
