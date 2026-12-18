"""
Deterministic parser for IATA RP 1745 Baggage Source Messages (BSM).

No AI involved: BSM is a fixed-format standard, so plain parsing is
free, fast, predictable and testable.

Supported elements:
  .V/  version and supplementary data (baggage source indicator, station)
  .F/  outbound flight
  .I/  inbound flight (transfer bags)
  .O/  onward flights (repeatable)
  .N/  bag tag numbers (10 digits + 3-digit count of consecutive tags)
  .P/  passenger name(s)
  .W/  pieces and weight
  .S/  reconciliation data (authority to load, seat, status, sequence)
  .L/  PNR / booking reference
Anything else is kept in `unparsed` so nothing is silently lost.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict

SOURCE_INDICATORS = {"L": "local", "T": "transfer", "X": "terminating", "R": "remote"}


@dataclass
class Flight:
    flight_number: str          # e.g. QR0001
    date: str                   # e.g. 18DEC (as sent; no year in BSM)
    destination: str | None = None
    travel_class: str | None = None


@dataclass
class Weight:
    unit: str                   # K = kilos, L = pounds
    pieces: int | None
    total: int | None


@dataclass
class Bsm:
    status: str = "NEW"                      # NEW, CHG or DEL
    version: str | None = None
    source: str | None = None                # local / transfer / terminating / remote
    station: str | None = None
    outbound: Flight | None = None
    inbound: Flight | None = None
    onward: list[Flight] = field(default_factory=list)
    bag_tags: list[str] = field(default_factory=list)
    passengers: list[str] = field(default_factory=list)
    weight: Weight | None = None
    authority_to_load: str | None = None
    seat: str | None = None
    pnr: str | None = None
    unparsed: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class BsmParseError(ValueError):
    pass


def _parse_flight(parts: list[str]) -> Flight:
    if len(parts) < 2:
        raise BsmParseError(f"Flight element too short: {'/'.join(parts)}")
    return Flight(
        flight_number=parts[0],
        date=parts[1],
        destination=parts[2] if len(parts) > 2 and parts[2] else None,
        travel_class=parts[3] if len(parts) > 3 and parts[3] else None,
    )


def _expand_tags(value: str) -> list[str]:
    """'0157123456002' -> ['0157123456', '0157123457'] (10-digit tag + 3-digit count)."""
    if len(value) != 13 or not value.isdigit():
        raise BsmParseError(f"Invalid tag element: {value}")
    first, count = int(value[:10]), int(value[10:])
    if count < 1:
        raise BsmParseError(f"Tag count must be >= 1: {value}")
    return [str(first + i).zfill(10) for i in range(count)]


def _parse_passengers(parts: list[str]) -> list[str]:
    """'.P/1KHAN/AHMEDMR' -> ['KHAN/AHMEDMR'];  '.P/2KHAN/AHMEDMR/SARAMRS' -> two names."""
    if not parts or not parts[0]:
        return []
    first = parts[0]
    digits = len(first) - len(first.lstrip("0123456789"))
    surname = first[digits:]
    given = parts[1:] or [""]
    return [f"{surname}/{g}".rstrip("/") for g in given]


def _int_or_none(text: str) -> int | None:
    return int(text) if text.isdigit() else None


def parse_bsm(text: str) -> Bsm:
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if not lines or lines[0] != "BSM":
        raise BsmParseError("Message must start with 'BSM'")
    if lines[-1] != "ENDBSM":
        raise BsmParseError("Message must end with 'ENDBSM'")

    bsm = Bsm()
    body = lines[1:-1]
    if body and body[0] in ("CHG", "DEL"):
        bsm.status = body[0]
        body = body[1:]

    last_code = None
    for line in body:
        if line.startswith("./"):            # continuation of the previous element
            code, value = last_code, line[2:]
        elif len(line) > 3 and line[0] == "." and line[2] == "/":
            code, value = line[1], line[3:]
        else:
            bsm.unparsed.append(line)
            continue
        last_code = code
        parts = value.split("/")

        if code == "V":
            v = parts[0]                      # e.g. 1LDOH
            bsm.version = v[:1] or None
            bsm.source = SOURCE_INDICATORS.get(v[1:2], v[1:2] or None)
            bsm.station = v[2:5] or None
        elif code == "F":
            bsm.outbound = _parse_flight(parts)
        elif code == "I":
            bsm.inbound = _parse_flight(parts)
        elif code == "O":
            bsm.onward.append(_parse_flight(parts))
        elif code == "N":
            bsm.bag_tags.extend(_expand_tags(parts[0]))
        elif code == "P":
            bsm.passengers.extend(_parse_passengers(parts))
        elif code == "W":
            bsm.weight = Weight(
                unit=parts[0],
                pieces=_int_or_none(parts[1]) if len(parts) > 1 else None,
                total=_int_or_none(parts[2]) if len(parts) > 2 else None,
            )
        elif code == "S":
            bsm.authority_to_load = parts[0] or None
            bsm.seat = parts[1] if len(parts) > 1 and parts[1] else None
        elif code == "L":
            bsm.pnr = parts[0] or None
        else:
            bsm.unparsed.append(line)

    return bsm


if __name__ == "__main__":
    import json
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "samples/bsm1.txt"
    with open(path, encoding="utf-8") as f:
        print(json.dumps(parse_bsm(f.read()).to_dict(), indent=2))