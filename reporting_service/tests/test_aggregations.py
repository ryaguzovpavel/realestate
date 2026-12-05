from datetime import UTC, datetime

from reporting_service.app.services.aggregations import (
    build_agents_report,
    build_revenue_report,
    filter_deals_by_created,
)


def test_filter_deals_by_period():
    deals = [
        {"created_at": "2026-01-15T10:00:00Z"},
        {"created_at": "2026-03-01T10:00:00Z"},
    ]
    start = datetime(2026, 2, 1, tzinfo=UTC)
    end = datetime(2026, 3, 31, 23, 59, 59, tzinfo=UTC)
    filtered = filter_deals_by_created(deals, start, end)
    assert len(filtered) == 1
    assert filtered[0]["created_at"].startswith("2026-03")


def test_build_agents_report_groups():
    properties = [{"agent_name": "А"}, {"agent_name": "А"}]
    deals = [{"agent_name": "А", "status": "closed", "amount": 100, "commission": 3}]
    rows = build_agents_report(properties, deals)
    assert rows[0]["agent"] == "А"
    assert rows[0]["properties"] == 2
    assert rows[0]["closed"] == 1
    assert rows[0]["commission"] == 3


def test_build_revenue_report_by_month():
    deals = [
        {"status": "closed", "closed_at": "2026-05-10T12:00:00Z", "amount": 1000, "commission": 30},
        {"status": "new", "closed_at": None, "amount": 500, "commission": 0},
    ]
    rows = build_revenue_report(deals)
    assert len(rows) == 1
    assert rows[0]["period"] == "2026-05"
    assert rows[0]["closed_deals"] == 1
