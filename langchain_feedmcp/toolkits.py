"""LangChain BaseToolkit wrapper for FeedMCP."""

from __future__ import annotations

from langchain_core.tools import BaseTool, BaseToolkit
from pydantic import ConfigDict, Field

from langchain_feedmcp._client import DEFAULT_BASE_URL, FeedMCPClient
from langchain_feedmcp.tools import (
    FeedMCPAccountTool,
    FeedMCPCallTool,
    FeedMCPDescribeTool,
    FeedMCPFindTool,
)


class FeedMCPToolkit(BaseToolkit):
    """Toolkit bundling FeedMCP discovery, schema inspection, execution, and balance tools."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_key: str | None = Field(default=None)
    base_url: str = Field(default=DEFAULT_BASE_URL)
    default_max_price: float | None = Field(default=None)
    include_paid: bool = Field(default=True)

    def get_tools(self) -> list[BaseTool]:
        client = FeedMCPClient(api_key=self.api_key, base_url=self.base_url)
        tools: list[BaseTool] = [
            FeedMCPFindTool(client=client),
            FeedMCPDescribeTool(client=client),
        ]
        if self.include_paid:
            tools.append(FeedMCPCallTool(client=client, default_max_price=self.default_max_price))
            tools.append(FeedMCPAccountTool(client=client))
        return tools
