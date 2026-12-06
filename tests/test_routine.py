from pathlib import Path

from tool_crib.cli import main
from tool_crib.routine import Event, read_log, recurring, replay


def ev(seq: int, action: str, tool: str = "", tool_type: str = "t", **kw: object) -> Event:
    return Event(seq, action, tool, tool_type, **kw)  # type: ignore[arg-type]


def rules(events: list[Event]) -> list[str]:
    return [f.rule for f in replay(events).findings]


def test_clean_cycle_has_no_findings() -> None:
    log = [
        ev(1, "add", "U1", location="A1"),
        ev(2, "checkout", "U1"),
        ev(3, "return", "U1", location="A1", condition="ok"),
    ]
    assert rules(log) == []


def test_purchase_needs_reconcile_and_approval() -> None:
    assert rules([ev(1, "purchase", "U9")]) == ["TC-07", "TC-08"]
    ok = [ev(1, "reconcile"), ev(2, "approve"), ev(3, "purchase", "U9")]
    assert rules(ok) == []


def test_duplicate_purchase_counted() -> None:
    log = [ev(1, "add", "U1"), ev(2, "reconcile"), ev(3, "approve"), ev(4, "purchase", "U2")]
    res = replay(log)
    assert res.duplicate_purchases == 1 and [f.rule for f in res.findings] == ["TC-09"]


def test_record_mismatch_and_unknown_unit() -> None:
    log = [
        ev(1, "add", "U1", location="A1"),
        ev(2, "count", "U1", location="B1"),
        ev(3, "count", "X", location="C"),
    ]
    assert rules(log) == ["TC-06", "TC-05"]


def test_return_without_inspection_and_open_checkout() -> None:
    log = [
        ev(1, "add", "U1"),
        ev(2, "add", "U2"),
        ev(3, "checkout", "U1"),
        ev(4, "return", "U1"),
        ev(5, "checkout", "U2"),
    ]
    res = replay(log)
    assert [f.rule for f in res.findings] == ["TC-04"]
    assert res.open_checkouts == ["U2"]


def test_search_minutes_add_up_and_recurring_rules() -> None:
    log = [
        ev(1, "search", minutes=10.0),
        ev(2, "search", minutes=5.0),
        ev(3, "purchase"),
        ev(4, "purchase"),
    ]
    res = replay(log)
    assert res.search_minutes == 15.0
    assert ("TC-07", 2) in recurring(res)


def test_model_log_and_demo(capsys) -> None:  # type: ignore[no-untyped-def]
    path = Path(__file__).parents[1] / "src/tool_crib/examples/model_log.csv"
    res = replay(read_log(path))
    assert res.duplicate_purchases == 1
    assert main(["demo"]) == 0
    assert "MODEL" in capsys.readouterr().out
