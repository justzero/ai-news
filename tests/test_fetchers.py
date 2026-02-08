import pytest
from src.fetchers.base import BaseFetcher
from src.storage.models import Article

class MockFetcher(BaseFetcher):
    source_name = "mock"

    async def fetch(self):
        return [
            Article(
                id=None, source="mock", title="Test", url="https://test.com",
                summary="Test summary", ai_summary=None, likes=10, comments=5,
                score=0, lang="en", published_at=None, fetched_at=None
            )
        ]

@pytest.mark.asyncio
async def test_base_fetcher_fetch():
    fetcher = MockFetcher({})
    articles = await fetcher.fetch()
    assert len(articles) == 1
    assert articles[0].source == "mock"


from src.fetchers.hackernews import HackerNewsFetcher

@pytest.mark.asyncio
async def test_hackernews_fetcher_parse():
    fetcher = HackerNewsFetcher({"ai_keywords": ["AI", "LLM"]})
    # 测试解析逻辑
    story = {
        "id": 123,
        "title": "New AI Model Released",
        "url": "https://example.com/ai",
        "score": 100,
        "descendants": 50,
        "time": 1707350400
    }
    article = fetcher._parse_story(story)
    assert article is not None
    assert article.title == "New AI Model Released"
    assert article.likes == 100
    assert article.comments == 50


from src.fetchers.rss import RSSFetcher

def test_rss_parse_entry():
    fetcher = RSSFetcher({
        "feeds": [{"name": "Test", "url": "https://test.com/rss", "lang": "en"}]
    })
    entry = {
        "title": "AI News",
        "link": "https://test.com/article",
        "summary": "Summary text",
        "published_parsed": (2026, 2, 8, 10, 0, 0, 0, 0, 0)
    }
    article = fetcher._parse_entry(entry, "Test Feed", "en")
    assert article.title == "AI News"
    assert article.source == "Test Feed"


from src.fetchers.reddit import RedditFetcher

def test_reddit_parse_post():
    fetcher = RedditFetcher({"subreddits": ["MachineLearning"]})
    post = {
        "title": "New paper on transformers",
        "url": "https://arxiv.org/paper",
        "score": 500,
        "num_comments": 100,
        "created_utc": 1707350400
    }
    article = fetcher._parse_post(post, "MachineLearning")
    assert article.likes == 500
    assert article.source == "Reddit/MachineLearning"
