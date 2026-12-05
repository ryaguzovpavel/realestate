from collections import defaultdict
from datetime import datetime
from typing import Any


def filter_deals_by_created(
    deals: list[dict],
    date_from: datetime | None,
    date_to: datetime | None,
) -> list[dict]:
    result = []
    for deal in deals:
        created = datetime.fromisoformat(deal["created_at"].replace("Z", "+00:00"))
        if date_from and created < date_from:
            continue
        if date_to and created > date_to:
            continue
        result.append(deal)
    return result


def build_agents_report(properties: list[dict], deals: list[dict]) -> list[dict[str, Any]]:
    stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "agent": "",
            "properties": 0,
            "viewings": 0,
            "deals": 0,
            "closed": 0,
            "amount_closed": 0.0,
            "commission": 0.0,
        }
    )

    for prop in properties:
        agent = prop.get("agent_name") or "—"
        row = stats[agent]
        row["agent"] = agent
        row["properties"] += 1

    for deal in deals:
        agent = deal.get("agent_name") or "—"
        row = stats[agent]
        row["agent"] = agent
        row["deals"] += 1
        if deal.get("status") == "closed":
            row["closed"] += 1
            row["amount_closed"] += float(deal.get("amount") or 0)
            row["commission"] += float(deal.get("commission") or 0)

    return sorted(stats.values(), key=lambda r: r["agent"])


def build_revenue_report(deals: list[dict]) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"period": "", "closed_deals": 0, "deals_amount": 0.0, "commission": 0.0}
    )
    for deal in deals:
        if deal.get("status") != "closed" or not deal.get("closed_at"):
            continue
        closed = datetime.fromisoformat(deal["closed_at"].replace("Z", "+00:00"))
        period = closed.strftime("%Y-%m")
        bucket = buckets[period]
        bucket["period"] = period
        bucket["closed_deals"] += 1
        bucket["deals_amount"] += float(deal.get("amount") or 0)
        bucket["commission"] += float(deal.get("commission") or 0)
    return sorted(buckets.values(), key=lambda r: r["period"])
