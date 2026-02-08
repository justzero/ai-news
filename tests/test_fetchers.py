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
