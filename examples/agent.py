"""Example: attach FeedMCPToolkit to a LangChain / LangGraph agent."""

import json
import os
from langchain_feedmcp import FeedMCPToolkit


def main() -> None:
    toolkit = FeedMCPToolkit(
        api_key=os.environ.get("FEEDMCP_API_KEY"),
        default_max_price=0.05,  # safety cap per call (USD)
    )
    tools = toolkit.get_tools()
    print("Loaded tools:", [t.name for t in tools])

    # Free discovery (works without FEEDMCP_API_KEY)
    find_tool = tools[0]
    raw = find_tool.invoke({"query": "xiaohongshu notes"})
    items = json.loads(raw).get("items", [])
    print(f"Matched {len(items)} endpoints; top 3:")
    for item in items[:3]:
        print(f"  - {item['id']} (${item['price']}) — {item.get('title_zh') or item.get('title_en')}")


if __name__ == "__main__":
    main()
