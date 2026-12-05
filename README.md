# langchain-feedmcp

**LangChain 与 LangGraph 的 FeedMCP 官方工具包：让 Python Agent 用统一接口读取小红书（含蒲公英）、抖音（含星图与巨量算数）、微信公众号/视频号/搜一搜、微博、B站、知乎、快手及 TikTok、YouTube、X、Instagram、Reddit、LinkedIn 等 21 个平台 193 个公开数据接口。**

> [官网中文文档](https://feedmcp.com/zh/?utm_source=langchain) · [获取 API Key（送 $0.10 试用额度）](https://feedmcp.com/console/keys/?utm_source=langchain) · [FeedMCP 主仓库](https://github.com/FeedMCP/feedmcp)

---

## 安装

```bash
pip install langchain-feedmcp
# 或从 GitHub 安装
pip install git+https://github.com/FeedMCP/langchain-feedmcp.git
```

---

## 快速上手

```python
import os
from langchain_feedmcp import FeedMCPToolkit

toolkit = FeedMCPToolkit(
    api_key=os.environ.get("FEEDMCP_API_KEY"),  # find / describe 免 Key 免费
    default_max_price=0.05,  # 可选：单次调用价格上限保护 (X-Max-Price)
)
tools = toolkit.get_tools()
# [FeedMCPFindTool, FeedMCPDescribeTool, FeedMCPCallTool, FeedMCPAccountTool]
```

### 配合 LangGraph / LangChain Agent 使用

```python
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langchain_feedmcp import FeedMCPToolkit

llm = ChatOpenAI(model="gpt-4o-mini")
tools = FeedMCPToolkit(default_max_price=0.05).get_tools()
agent = create_react_agent(llm, tools)

result = agent.invoke({
    "messages": [("user", "帮我找小红书上关于露营装备的高赞笔记，先查接口单价再拉取第一页")]
})
```

---

## 内置工具

| 工具名 | 鉴权 | 费用 | 说明 |
| --- | --- | --- | --- |
| `feedmcp_find` | 免 Key | 免费 | 自然语言搜索匹配的 193 个接口与单价 |
| `feedmcp_describe` | 免 Key | 免费 | 查看指定接口的必填参数、枚举值与精确单价 |
| `feedmcp_call` | API Key | 按次计费（$0.0003 起，失败免费） | 执行单页数据查询，内置 `X-Max-Price` 与 `Idempotency-Key` |
| `feedmcp_account` | API Key | 免费 | 查询当前账户 USD 余额与近 24 小时用量 |

---

## 测试

```bash
uv run --with langchain-core --with httpx python -m unittest discover -s tests -v
```

## License

MIT
