import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock
from src.pusher.feishu import FeishuPusher
from src.storage.models import Article

def test_build_card_message():
    pusher = FeishuPusher({"webhook_url": "https://test.com"})
    articles = [
        Article(
            id=1, source="Hacker News", title="GPT-5 Released",
            url="https://example.com", summary=None,
            ai_summary="OpenAI 发布了 GPT-5，性能提升显著",
            likes=1000, comments=200, score=10.5, lang="en",
            published_at=datetime.now(), fetched_at=datetime.now()
        )
    ]

    card = pusher._build_card(articles, "morning")

    assert card["card"]["header"]["title"]["content"] == "🔥 AI 日报 - 早间版"
    assert len(card["card"]["elements"]) > 0

@pytest.mark.asyncio
async def test_push_success():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"code": 0}

    with patch('src.pusher.feishu.httpx.AsyncClient') as mock_client:
        mock_client.return_value.post = AsyncMock(return_value=mock_response)

        pusher = FeishuPusher({"webhook_url": "https://test.com"})
        articles = [
            Article(
                id=1, source="HN", title="Test", url="https://test.com",
                summary=None, ai_summary="摘要", likes=100, comments=50,
                score=5, lang="en", published_at=datetime.now(),
                fetched_at=datetime.now()
            )
        ]

        result = await pusher.push(articles, "morning")
        assert result is True
