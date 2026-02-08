import pytest
from datetime import datetime, timedelta
from src.processor.scorer import calculate_score
from src.storage.models import Article

def test_calculate_score():
    article = Article(
        id=None, source="HN", title="Test", url="https://test.com",
        summary=None, ai_summary=None, likes=100, comments=50,
        score=0, lang="en",
        published_at=datetime.now() - timedelta(hours=2),
        fetched_at=datetime.now()
    )
    score = calculate_score(article)
    assert score > 0
    assert isinstance(score, float)

def test_older_articles_score_lower():
    now = datetime.now()
    new_article = Article(
        id=None, source="HN", title="New", url="https://new.com",
        summary=None, ai_summary=None, likes=100, comments=50,
        score=0, lang="en", published_at=now - timedelta(hours=1),
        fetched_at=now
    )
    old_article = Article(
        id=None, source="HN", title="Old", url="https://old.com",
        summary=None, ai_summary=None, likes=100, comments=50,
        score=0, lang="en", published_at=now - timedelta(hours=24),
        fetched_at=now
    )

    new_score = calculate_score(new_article)
    old_score = calculate_score(old_article)
    assert new_score > old_score


from src.processor.dedup import deduplicate

def test_deduplicate_by_url():
    articles = [
        Article(id=None, source="A", title="Title 1", url="https://same.com",
                summary=None, ai_summary=None, likes=10, comments=5, score=1,
                lang="en", published_at=None, fetched_at=None),
        Article(id=None, source="B", title="Title 2", url="https://same.com",
                summary=None, ai_summary=None, likes=20, comments=10, score=2,
                lang="en", published_at=None, fetched_at=None),
    ]
    result = deduplicate(articles)
    assert len(result) == 1
    assert result[0].likes == 20  # 保留分数高的

def test_deduplicate_by_similar_title():
    articles = [
        Article(id=None, source="A", title="OpenAI releases GPT-5", url="https://a.com",
                summary=None, ai_summary=None, likes=10, comments=5, score=1,
                lang="en", published_at=None, fetched_at=None),
        Article(id=None, source="B", title="OpenAI Releases GPT-5!", url="https://b.com",
                summary=None, ai_summary=None, likes=20, comments=10, score=2,
                lang="en", published_at=None, fetched_at=None),
    ]
    result = deduplicate(articles)
    assert len(result) == 1
