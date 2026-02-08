from datetime import datetime
from typing import List, Optional
from .base import BaseFetcher
from src.storage.models import Article

class HackerNewsFetcher(BaseFetcher):
    source_name = "Hacker News"
    BASE_URL = "https://hacker-news.firebaseio.com/v0"

    def __init__(self, config: dict):
        super().__init__(config)
        self.ai_keywords = [kw.lower() for kw in config.get("ai_keywords", ["AI", "LLM", "GPT"])]

    async def fetch(self) -> List[Article]:
        articles = []

        # 获取 top stories
        resp = await self.client.get(f"{self.BASE_URL}/topstories.json")
        story_ids = resp.json()[:100]  # 取前100条

        for story_id in story_ids:
            story_resp = await self.client.get(f"{self.BASE_URL}/item/{story_id}.json")
            story = story_resp.json()

            if story and self._is_ai_related(story):
                article = self._parse_story(story)
                if article:
                    articles.append(article)

        return articles

    def _is_ai_related(self, story: dict) -> bool:
        title = story.get("title", "").lower()
        return any(kw in title for kw in self.ai_keywords)

    def _parse_story(self, story: dict) -> Optional[Article]:
        if not story.get("url"):
            return None

        return Article(
            id=None,
            source=self.source_name,
            title=story.get("title", ""),
            url=story.get("url", ""),
            summary=None,
            ai_summary=None,
            likes=story.get("score", 0),
            comments=story.get("descendants", 0),
            score=0,  # 后续计算
            lang="en",
            published_at=datetime.fromtimestamp(story.get("time", 0)),
            fetched_at=datetime.now()
        )
