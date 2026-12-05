"""LangChain BaseTool implementations for FeedMCP."""

from __future__ import annotations

import json
from typing import Any, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, ConfigDict, Field

from langchain_feedmcp._client import FeedMCPClient


def _dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False)


class _FindInput(BaseModel):
    query: str = Field(
        description=(
            "Natural-language query to search FeedMCP endpoints and prices "
            "(e.g. 'xiaohongshu notes search', 'douyin comments', 'wechat official account articles')."
        )
    )


class _DescribeInput(BaseModel):
    endpoint: str = Field(
        description="FeedMCP endpoint ID (e.g. 'xiaohongshu.notes.search', 'douyin.videos.comments.list')."
    )


class _CallInput(BaseModel):
    endpoint: str = Field(
        description="FeedMCP endpoint ID discovered via feedmcp_find (e.g. 'xiaohongshu.notes.search')."
    )
    params: dict[str, Any] = Field(
        default_factory=dict,
        description="Query parameters for the endpoint (e.g. {'keyword': 'camping', 'sort': 'likes'}).",
    )
    max_price: float | None = Field(
        default=None,
        description="Optional USD safety cap sent as X-Max-Price; call is rejected free if price exceeds cap.",
    )
    idempotency_key: str | None = Field(
        default=None,
        description="Optional idempotency key to avoid duplicate billing on retries.",
    )
    view: str | None = Field(
        default=None,
        description="Optional view mode ('full' includes reviewed raw platform business fields).",
    )


class _AccountInput(BaseModel):
    pass


class FeedMCPFindTool(BaseTool):
    """Search FeedMCP's 193 endpoints across 21 social platforms (free, no key)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "feedmcp_find"
    description: str = (
        "Search FeedMCP social media & market data endpoints and per-call USD prices across 21 platforms "
        "(Xiaohongshu, Douyin, WeChat, Weibo, Bilibili, Zhihu, Kuaishou, TikTok, YouTube, X, Instagram, Reddit, LinkedIn, Meta/Google Ads). "
        "Free and requires no API key."
    )
    args_schema: Type[BaseModel] = _FindInput
    client: FeedMCPClient = Field(default_factory=FeedMCPClient)

    def _run(self, query: str) -> str:
        return _dumps(self.client.find(query))

    async def _arun(self, query: str) -> str:
        return _dumps(await self.client.afind(query))


class FeedMCPDescribeTool(BaseTool):
    """Inspect parameters and exact price of one FeedMCP endpoint (free, no key)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "feedmcp_describe"
    description: str = (
        "Inspect required parameters, enums, response object type, and exact per-call USD price "
        "for a FeedMCP endpoint ID before calling it. Free and requires no API key."
    )
    args_schema: Type[BaseModel] = _DescribeInput
    client: FeedMCPClient = Field(default_factory=FeedMCPClient)

    def _run(self, endpoint: str) -> str:
        return _dumps(self.client.describe(endpoint))

    async def _arun(self, endpoint: str) -> str:
        return _dumps(await self.client.adescribe(endpoint))


class FeedMCPCallTool(BaseTool):
    """Execute one FeedMCP endpoint call (pay per call from $0.0003; failed calls free)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "feedmcp_call"
    description: str = (
        "Fetch one page of normalized public social media, creator, ad library, or trend JSON data "
        "from a FeedMCP endpoint (e.g. 'xiaohongshu.notes.search', 'douyin.videos.comments.list', "
        "'wechat_mp.accounts.articles.list'). Pay per call from $0.0003; failed calls are free."
    )
    args_schema: Type[BaseModel] = _CallInput
    client: FeedMCPClient = Field(default_factory=FeedMCPClient)
    default_max_price: float | None = Field(
        default=None,
        description="Optional default X-Max-Price cap applied when caller does not specify max_price.",
    )

    def _run(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        max_price: float | None = None,
        idempotency_key: str | None = None,
        view: str | None = None,
    ) -> str:
        effective_cap = max_price if max_price is not None else self.default_max_price
        return _dumps(
            self.client.call(
                endpoint,
                params or {},
                max_price=effective_cap,
                idempotency_key=idempotency_key,
                view=view,
            )
        )

    async def _arun(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        max_price: float | None = None,
        idempotency_key: str | None = None,
        view: str | None = None,
    ) -> str:
        effective_cap = max_price if max_price is not None else self.default_max_price
        return _dumps(
            await self.client.acall(
                endpoint,
                params or {},
                max_price=effective_cap,
                idempotency_key=idempotency_key,
                view=view,
            )
        )


class FeedMCPAccountTool(BaseTool):
    """Check FeedMCP account credit balance and 24-hour usage (free, API key required)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "feedmcp_account"
    description: str = "Check FeedMCP account USD balance and 24-hour call spend. Free; requires FEEDMCP_API_KEY."
    args_schema: Type[BaseModel] = _AccountInput
    client: FeedMCPClient = Field(default_factory=FeedMCPClient)

    def _run(self) -> str:
        return _dumps(self.client.account())

    async def _arun(self) -> str:
        return _dumps(await self.client.aaccount())
