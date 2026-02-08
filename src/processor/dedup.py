import re
from typing import List
from src.storage.models import Article

def deduplicate(articles: List[Article]) -> List[Article]:
    seen_urls = {}
    seen_titles = {}
    result = []

    # 按分数排序，优先保留高分文章
    sorted_articles = sorted(articles, key=lambda a: a.score, reverse=True)

    for article in sorted_articles:
        url_key = _normalize_url(article.url)
        title_key = _normalize_title(article.title)

        # URL 去重
        if url_key in seen_urls:
            continue

        # 标题相似度去重
        is_duplicate = False
        for existing_title in seen_titles:
            if _is_similar(title_key, existing_title):
                is_duplicate = True
                break

        if is_duplicate:
            continue

        seen_urls[url_key] = True
        seen_titles[title_key] = True
        result.append(article)

    return result

def _normalize_url(url: str) -> str:
    # 移除协议、www、尾部斜杠
    url = re.sub(r'^https?://(www\.)?', '', url.lower())
    return url.rstrip('/')

def _normalize_title(title: str) -> str:
    # 小写、移除标点、多空格合并
    title = title.lower()
    title = re.sub(r'[^\w\s]', '', title)
    title = re.sub(r'\s+', ' ', title).strip()
    return title

def _is_similar(title1: str, title2: str, threshold: float = 0.8) -> bool:
    words1 = set(title1.split())
    words2 = set(title2.split())

    if not words1 or not words2:
        return False

    intersection = len(words1 & words2)
    union = len(words1 | words2)

    return intersection / union >= threshold
