"""Replay a crib's event log and name every break in the routine.

The routine: a job needs a tool -> check location, stock and condition -> ready: retrieve,
use, inspect, return and update the record; missing or unfit: reconcile the record, then
arrange an approved repair or purchase -> review discrepancies and recurring problems.
"""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ACTIONS = {
    "add",
    "checkout",
    "return",
    "count",
    "search",
    "reconcile",
    "approve",
    "purchase",
    "repair",
}


@dataclass(frozen=True)
class Event:
    seq: int
    action: str
    tool: str  # a tool unit ID, or a tool type for purchase, approve and search
    tool_type: str
    location: str = ""
    condition: str = ""
    minutes: float = 0.0
    note: str = ""


@dataclass
class Unit:
    tool_type: str
    location: str
    condition: str = "ok"
    out: bool = False


@dataclass(frozen=True)
class Finding:
    seq: int
    rule: str
    message: str


@dataclass
class Result:
    findings: list[Finding] = field(default_factory=list)
    duplicate_purchases: int = 0
    search_minutes: float = 0.0
    purchases: int = 0
    open_checkouts: list[str] = field(default_factory=list)


def read_log(path: Path) -> list[Event]:
    events = []
    with path.open(newline="") as handle:
        for i, r in enumerate(csv.DictReader(handle), start=1):
            action = r["action"].strip()
            if action not in ACTIONS:
                raise ValueError(f"line {i}: unknown action {action!r}")
            events.append(
                Event(
                    seq=i,
                    action=action,
                    tool=r["tool"].strip(),
                    tool_type=r["tool_type"].strip(),
                    location=r.get("location", "").strip(),
                    condition=r.get("condition", "").strip(),
                    minutes=float(r.get("minutes") or 0),
                    note=r.get("note", "").strip(),
                )
            )
    return events


def replay(events: list[Event]) -> Result:
    units: dict[str, Unit] = {}
    reconciled: set[str] = set()
    approved: set[str] = set()
    res = Result()

    def usable(tool_type: str) -> list[str]:
        return [
            uid
            for uid, u in units.items()
            if u.tool_type == tool_type and u.condition == "ok" and not u.out
        ]

    for e in events:
        if e.action == "add":
            units[e.tool] = Unit(e.tool_type, e.location, e.condition or "ok")
        elif e.action == "checkout":
            u = units.get(e.tool)
            if u is None:
                res.findings.append(Finding(e.seq, "TC-01", f"{e.tool} is not in the record."))
                continue
            if u.condition != "ok":
                res.findings.append(
                    Finding(e.seq, "TC-02", f"{e.tool} was issued while marked {u.condition}.")
                )
            u.out = True
        elif e.action == "return":
            u = units.get(e.tool)
            if u is None or not u.out:
                res.findings.append(
                    Finding(e.seq, "TC-03", f"{e.tool} returned without a checkout.")
                )
                continue
            u.out = False
            u.location = e.location or u.location
            if not e.condition:
                res.findings.append(
                    Finding(e.seq, "TC-04", f"{e.tool} returned without an inspection result.")
                )
            else:
                u.condition = e.condition
        elif e.action == "count":
            u = units.get(e.tool)
            if u is None:
                res.findings.append(
                    Finding(e.seq, "TC-05", f"{e.tool} found on the shelf but not in the record.")
                )
                units[e.tool] = Unit(e.tool_type, e.location)
            elif u.location != e.location:
                res.findings.append(
                    Finding(
                        e.seq,
                        "TC-06",
                        f"{e.tool} recorded at {u.location}, found at {e.location}.",
                    )
                )
                u.location = e.location
        elif e.action == "search":
            res.search_minutes += e.minutes
        elif e.action == "reconcile":
            reconciled.add(e.tool_type)
        elif e.action == "approve":
            approved.add(e.tool_type)
        elif e.action in {"purchase", "repair"}:
            if e.action == "purchase":
                res.purchases += 1
            if e.tool_type not in reconciled:
                res.findings.append(
                    Finding(
                        e.seq,
                        "TC-07",
                        f"{e.action} of {e.tool_type} before the record was reconciled.",
                    )
                )
            if e.tool_type not in approved:
                res.findings.append(
                    Finding(e.seq, "TC-08", f"{e.action} of {e.tool_type} without approval.")
                )
            if e.action == "purchase" and usable(e.tool_type):
                res.duplicate_purchases += 1
                res.findings.append(
                    Finding(
                        e.seq,
                        "TC-09",
                        f"Duplicate purchase: {e.tool_type} bought while "
                        f"{', '.join(usable(e.tool_type))} was usable in the record.",
                    )
                )
            if e.action == "purchase" and e.tool:
                units[e.tool] = Unit(e.tool_type, e.location or "receiving")
            reconciled.discard(e.tool_type)
            approved.discard(e.tool_type)
    res.open_checkouts = sorted(uid for uid, u in units.items() if u.out)
    return res


def recurring(result: Result) -> list[tuple[str, int]]:
    """Rules that fired more than once: the input for revising the routine and training."""
    counts = Counter(f.rule for f in result.findings)
    return [(rule, n) for rule, n in sorted(counts.items()) if n > 1]
