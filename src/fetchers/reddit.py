from datetime import datetime
from typing import List, Optional
from .base import BaseFetcher
from src.storage.models import Article

class RedditFetcher(BaseFetcher):
    source_name = "Reddit"

    def __init__(self, config: dict):
        super().__init__(config)
        self.subreddits = config.get("subreddits", ["MachineLearning"])
        self.client.headers["User-Agent"] = "AI-News-Bot/1.0"

    async def fetch(self) -> List[Article]:
        articles = []

        for subreddit in self.subreddits:
            sub_articles = await self._fetch_subreddit(subreddit)
            articles.extend(sub_articles)

        return articles

    async def _fetch_subreddit(self, subreddit: str) -> List[Article]:
        url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit=25"

        try:
            resp = await self.client.get(url)
            data = resp.json()

            articles = []
            for child in data.get("data", {}).get("children", []):
                post = child.get("data", {})
                article = self._parse_post(post, subreddit)
                if article:
                    articles.append(article)

            return articles
        except Exception as e:
            print(f"Error fetching r/{subreddit}: {e}")
            return []

    def _parse_post(self, post: dict, subreddit: str) -> Optional[Article]:
        title = post.get("title", "")
        url = post.get("url", "")

        # 跳过自帖子
        if post.get("is_self") and not post.get("selftext"):
            url = f"https://reddit.com{post.get('permalink', '')}"

        if not title:
            return None

        return Article(
            id=None,
            source=f"Reddit/{subreddit}",
            title=title,
            url=url,
            summary=post.get("selftext", "")[:500] if post.get("selftext") else None,
            ai_summary=None,
            likes=post.get("score", 0),
            comments=post.get("num_comments", 0),
            score=0,
            lang="en",
            published_at=datetime.fromtimestamp(post.get("created_utc", 0)),
            fetched_at=datetime.now()
        )
