import asyncio
import json
import unittest

import httpx

from langchain_feedmcp import (
    FeedMCPAccountTool,
    FeedMCPCallTool,
    FeedMCPClient,
    FeedMCPError,
    FeedMCPFindTool,
    FeedMCPDescribeTool,
    FeedMCPToolkit,
    endpoint_to_path,
)


class TestLangChainFeedMCP(unittest.TestCase):
    def test_endpoint_to_path(self) -> None:
        self.assertEqual(endpoint_to_path("xiaohongshu.notes.search"), "/v1/xiaohongshu/notes/search")
        self.assertEqual(endpoint_to_path("wechat_mp.articles.stats"), "/v1/wechat_mp/articles/stats")
        self.assertEqual(endpoint_to_path("/v1/douyin/trends/list"), "/v1/douyin/trends/list")

    def test_mock_client_headers_and_errors(self) -> None:
        captured: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            captured.append(request)
            if request.url.path == "/v1/xiaohongshu/notes/search":
                return httpx.Response(
                    200,
                    json={
                        "code": "ok",
                        "data": {"items": [{"id": "n1", "title": "Camping"}]},
                        "meta": {"billing": {"charged": True, "amount": "0.03"}},
                    },
                )
            if request.url.path == "/v1/me":
                return httpx.Response(200, json={"user": {"balance": "0.10"}})
            return httpx.Response(
                402,
                json={"error": {"code": "insufficient_balance", "message": "Top up required"}},
            )

        client = FeedMCPClient(
            api_key="fmk_test_123",
            transport=httpx.MockTransport(handler),
            async_transport=httpx.MockTransport(handler),
        )

        call_tool = FeedMCPCallTool(client=client, default_max_price=0.05)
        out = json.loads(
            call_tool.invoke(
                {
                    "endpoint": "xiaohongshu.notes.search",
                    "params": {"keyword": "露营"},
                    "idempotency_key": "idem-1",
                }
            )
        )
        self.assertEqual(out["code"], "ok")
        self.assertEqual(captured[-1].headers["authorization"], "Bearer fmk_test_123")
        self.assertEqual(captured[-1].headers["x-max-price"], "0.05")
        self.assertEqual(captured[-1].headers["idempotency-key"], "idem-1")

        acct = json.loads(FeedMCPAccountTool(client=client).invoke({}))
        self.assertEqual(acct["user"]["balance"], "0.10")

        # Async call check
        async_out = json.loads(
            asyncio.run(call_tool.ainvoke({"endpoint": "xiaohongshu.notes.search", "params": {"keyword": "露营"}}))
        )
        self.assertEqual(async_out["code"], "ok")

        # Error mapping check
        with self.assertRaises(FeedMCPError) as ctx:
            client.call("douyin.videos.search", {"keyword": "test"})
        self.assertEqual(ctx.exception.status_code, 402)
        self.assertEqual(ctx.exception.code, "insufficient_balance")

    def test_toolkit_tool_list(self) -> None:
        tk = FeedMCPToolkit(api_key="fmk_test", default_max_price=0.05)
        names = [t.name for t in tk.get_tools()]
        self.assertEqual(names, ["feedmcp_find", "feedmcp_describe", "feedmcp_call", "feedmcp_account"])

        ro = FeedMCPToolkit(include_paid=False)
        self.assertEqual([t.name for t in ro.get_tools()], ["feedmcp_find", "feedmcp_describe"])

    def test_live_free_find_and_describe(self) -> None:
        client = FeedMCPClient(api_key="")
        found = json.loads(FeedMCPFindTool(client=client).invoke({"query": "xiaohongshu notes"}))
        self.assertIn("items", found)
        self.assertGreater(len(found["items"]), 0)

        desc = json.loads(FeedMCPDescribeTool(client=client).invoke({"endpoint": "xiaohongshu.notes.search"}))
        self.assertEqual(desc.get("id"), "xiaohongshu.notes.search")


if __name__ == "__main__":
    unittest.main()
