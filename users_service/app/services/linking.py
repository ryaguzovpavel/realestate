import logging

import httpx

from users_service.app.core.config import settings

logger = logging.getLogger(__name__)


def count_matching_deals(full_name: str) -> int:
    """Считает сделки, где ФИО совпадает с клиентом или агентом (без учёта регистра)."""
    target = full_name.strip().casefold()
    if not target:
        return 0
    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(f"{settings.deal_service_url.rstrip('/')}/api/v1/deals")
            response.raise_for_status()
            deals = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Не удалось проверить сделки для привязки: %s", exc)
        return 0
    count = 0
    for deal in deals:
        client_name = str(deal.get("client_name", "")).strip().casefold()
        agent_name = str(deal.get("agent_name", "")).strip().casefold()
        if target in (client_name, agent_name):
            count += 1
    return count
