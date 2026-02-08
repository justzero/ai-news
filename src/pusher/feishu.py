from datetime import datetime
from typing import List
import httpx
from src.storage.models import Article

class FeishuPusher:
    def __init__(self, config: dict):
        self.webhook_url = config.get("webhook_url")
        self.client = httpx.AsyncClient(timeout=30.0)

    async def push(self, articles: List[Article], period: str = "morning") -> bool:
        if not articles:
            return True

        card = self._build_card(articles, period)

        try:
            resp = await self.client.post(self.webhook_url, json=card)
            result = resp.json()
            return result.get("code") == 0
        except Exception as e:
            print(f"Push error: {e}")
            return False

    def _build_card(self, articles: List[Article], period: str) -> dict:
        title = "🔥 AI 日报 - 早间版" if period == "morning" else "🔥 AI 日报 - 晚间版"
        date_str = datetime.now().strftime("%Y.%m.%d")

        elements = []

        for i, article in enumerate(articles[:20], 1):
            summary = article.ai_summary or article.summary or ""
            if len(summary) > 100:
                summary = summary[:100] + "..."

            hot_display = self._format_hot(article.likes)

            elements.append({
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"**{i}. {article.title}**\n{summary}\n🔥 热度: {hot_display} | 📰 {article.source}"
                }
            })

            elements.append({
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "🔗 阅读原文"},
                        "type": "primary",
                        "url": article.url
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "⭐ 收藏"},
                        "type": "default",
                        "value": {"article_id": article.id}
                    }
                ]
            })

            elements.append({"tag": "hr"})

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "subtitle": {"tag": "plain_text", "content": date_str},
                    "template": "blue"
                },
                "elements": elements
            }
        }

    def _format_hot(self, likes: int) -> str:
        if likes >= 1000:
            return f"{likes / 1000:.1f}k"
        return str(likes)

    async def close(self):
        await self.client.aclose()
