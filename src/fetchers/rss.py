from datetime import datetime
from typing import List, Optional
from time import mktime
import feedparser
from .base import BaseFetcher
from src.storage.models import Article

class RSSFetcher(BaseFetcher):
    source_name = "RSS"

    def __init__(self, config: dict):
        super().__init__(config)
        self.feeds = config.get("feeds", [])

    async def fetch(self) -> List[Article]:
        articles = []

        for feed_config in self.feeds:
            feed_articles = await self._fetch_feed(feed_config)
            articles.extend(feed_articles)

        return articles

    async def _fetch_feed(self, feed_config: dict) -> List[Article]:
        url = feed_config["url"]
        name = feed_config["name"]
        lang = feed_config.get("lang", "en")

        try:
            resp = await self.client.get(url)
            feed = feedparser.parse(resp.text)

            articles = []
            for entry in feed.entries[:20]:  # 每个源最多20条
                article = self._parse_entry(entry, name, lang)
                if article:
                    articles.append(article)

            return articles
        except Exception as e:
            print(f"Error fetching {name}: {e}")
            return []

    def _parse_entry(self, entry: dict, source_name: str, lang: str) -> Optional[Article]:
        title = entry.get("title", "")
        link = entry.get("link", "")

        if not title or not link:
            return None

        summary = entry.get("summary", "")[:500] if entry.get("summary") else None

        published_at = None
        if entry.get("published_parsed"):
            published_at = datetime.fromtimestamp(mktime(entry["published_parsed"]))

        return Article(
            id=None,
            source=source_name,
            title=title,
            url=link,
            summary=summary,
            ai_summary=None,
            likes=0,
            comments=0,
            score=0,
            lang=lang,
            published_at=published_at,
            fetched_at=datetime.now()
        )
