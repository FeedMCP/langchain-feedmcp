"""HTTP client for the FeedMCP REST API."""

from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.feedmcp.com"
DEFAULT_TIMEOUT = 60.0


class FeedMCPError(RuntimeError):
    """Raised when the FeedMCP API returns an error response."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        code: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.details = details


def endpoint_to_path(endpoint: str) -> str:
    """Convert a dot-separated FeedMCP endpoint ID into its /v1/... path."""
    cleaned = endpoint.strip().strip("/")
    if not cleaned:
        raise ValueError("endpoint must be a non-empty FeedMCP endpoint ID")
    if cleaned.startswith("v1/"):
        return f"/{cleaned}"
    return "/v1/" + cleaned.replace(".", "/")


class FeedMCPClient:
    """Synchronous and asynchronous HTTP wrapper for FeedMCP."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.BaseTransport | None = None,
        async_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("FEEDMCP_API_KEY", "")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._transport = transport
        self._async_transport = async_transport

    def _headers(
        self,
        *,
        require_auth: bool = False,
        max_price: float | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, str]:
        headers: dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": "langchain-feedmcp/0.1.0",
        }
        if self.api_key:
            token = self.api_key if self.api_key.startswith("Bearer ") else f"Bearer {self.api_key}"
            headers["Authorization"] = token
        elif require_auth:
            raise FeedMCPError(
                "FEEDMCP_API_KEY is required for this endpoint. "
                "Get a key ($0.10 free trial, no card) at https://feedmcp.com/console/keys/?utm_source=langchain",
                status_code=401,
                code="missing_api_key",
            )
        if max_price is not None:
            headers["X-Max-Price"] = str(max_price)
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    @staticmethod
    def _parse_response(resp: httpx.Response) -> dict[str, Any]:
        try:
            body = resp.json()
        except Exception:
            body = {"message": resp.text}

        if resp.is_error:
            err = body.get("error") if isinstance(body, dict) and isinstance(body.get("error"), dict) else body
            code = err.get("code") if isinstance(err, dict) else None
            msg = (
                (err.get("message") if isinstance(err, dict) else None)
                or f"FeedMCP HTTP {resp.status_code}"
            )
            raise FeedMCPError(msg, status_code=resp.status_code, code=code, details=body)

        return body if isinstance(body, dict) else {"data": body}

    def _request(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        require_auth: bool = False,
        max_price: float | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        headers = self._headers(
            require_auth=require_auth,
            max_price=max_price,
            idempotency_key=idempotency_key,
        )
        with httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            transport=self._transport,
        ) as client:
            resp = client.get(path, params=clean_params, headers=headers)
        return self._parse_response(resp)

    async def _arequest(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        require_auth: bool = False,
        max_price: float | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        headers = self._headers(
            require_auth=require_auth,
            max_price=max_price,
            idempotency_key=idempotency_key,
        )
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            transport=self._async_transport,
        ) as client:
            resp = await client.get(path, params=clean_params, headers=headers)
        return self._parse_response(resp)

    def find(self, query: str) -> dict[str, Any]:
        """Search endpoints and prices by natural language query (free, no key)."""
        return self._request("/v1/catalog/search", params={"q": query})

    async def afind(self, query: str) -> dict[str, Any]:
        return await self._arequest("/v1/catalog/search", params={"q": query})

    def describe(self, endpoint: str) -> dict[str, Any]:
        """Inspect parameters, schema, and price for a single endpoint (free, no key)."""
        return self._request(f"/v1/catalog/endpoints/{endpoint.strip()}")

    async def adescribe(self, endpoint: str) -> dict[str, Any]:
        return await self._arequest(f"/v1/catalog/endpoints/{endpoint.strip()}")

    def status(self) -> dict[str, Any]:
        """Fetch live platform health status (free, no key)."""
        return self._request("/v1/catalog/status")

    def account(self) -> dict[str, Any]:
        """Fetch account balance and 24h usage (free, API key required)."""
        return self._request("/v1/me", require_auth=True)

    async def aaccount(self) -> dict[str, Any]:
        return await self._arequest("/v1/me", require_auth=True)

    def call(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        *,
        max_price: float | None = None,
        idempotency_key: str | None = None,
        view: str | None = None,
    ) -> dict[str, Any]:
        """Call a FeedMCP data endpoint (pay per call from $0.0003; failed calls free)."""
        query = dict(params or {})
        if view:
            query["view"] = view
        return self._request(
            endpoint_to_path(endpoint),
            params=query,
            require_auth=True,
            max_price=max_price,
            idempotency_key=idempotency_key,
        )

    async def acall(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        *,
        max_price: float | None = None,
        idempotency_key: str | None = None,
        view: str | None = None,
    ) -> dict[str, Any]:
        query = dict(params or {})
        if view:
            query["view"] = view
        return await self._arequest(
            endpoint_to_path(endpoint),
            params=query,
            require_auth=True,
            max_price=max_price,
            idempotency_key=idempotency_key,
        )
