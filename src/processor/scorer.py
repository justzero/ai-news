from datetime import datetime, timedelta
from math import log
from src.storage.models import Article

def calculate_score(article: Article, now: datetime = None) -> float:
    if now is None:
        now = datetime.now()

    # 热度分数: log(1 + likes) * 0.4 + log(1 + comments) * 0.4
    engagement_score = (
        log(1 + article.likes) * 0.4 +
        log(1 + article.comments) * 0.4
    )

    # 时效性分数: 越新越高
    if article.published_at:
        hours_old = (now - article.published_at).total_seconds() / 3600
        recency_factor = max(0, 1 - hours_old / 48)  # 48小时内线性衰减
    else:
        recency_factor = 0.5

    # 来源权重
    source_weight = _get_source_weight(article.source)

    final_score = (engagement_score + recency_factor * 2) * source_weight
    return round(final_score, 4)

def _get_source_weight(source: str) -> float:
    weights = {
        "Hacker News": 1.2,
        "Reddit/MachineLearning": 1.1,
        "OpenAI Blog": 1.5,
        "Anthropic Blog": 1.5,
        "机器之心": 1.0,
        "量子位": 1.0,
    }
    for key, weight in weights.items():
        if key in source:
            return weight
    return 1.0
