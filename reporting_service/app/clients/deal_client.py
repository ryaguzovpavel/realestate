import httpx

from reporting_service.app.core.config import settings


class DealServiceError(Exception):
    pass


class DealClient:
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = (base_url or settings.deal_service_url).rstrip("/")

    def list_deals(self) -> list[dict]:
        url = f"{self._base_url}/api/v1/deals"
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(url)
        except httpx.RequestError as exc:
            raise DealServiceError("Deal Service недоступен") from exc
        if response.status_code >= 400:
            raise DealServiceError(f"Deal Service: HTTP {response.status_code}")
        return response.json()
