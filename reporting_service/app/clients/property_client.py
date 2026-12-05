import httpx

from reporting_service.app.core.config import settings


class PropertyServiceError(Exception):
    pass


class PropertyClient:
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = (base_url or settings.property_service_url).rstrip("/")

    def list_properties(self) -> list[dict]:
        url = f"{self._base_url}/api/v1/properties"
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(url)
        except httpx.RequestError as exc:
            raise PropertyServiceError("Property Service недоступен") from exc
        if response.status_code >= 400:
            raise PropertyServiceError(f"Property Service: HTTP {response.status_code}")
        return response.json()
