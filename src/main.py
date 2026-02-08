import asyncio
from datetime import datetime

from src.config import load_config
from src.storage.database import Database
from src.fetchers.hackernews import HackerNewsFetcher
from src.fetchers.reddit import RedditFetcher
from src.fetchers.rss import RSSFetcher
from src.processor.scorer import calculate_score
from src.processor.dedup import deduplicate
from src.processor.summarizer import Summarizer
from src.pusher.feishu import FeishuPusher
from src.preference.learner import PreferenceLearner
from src.scheduler import NewsScheduler

class AINewsAgent:
    def __init__(self):
        self.config = load_config()
        self.db = Database()
        self.summarizer = Summarizer(self.config["llm"])
        self.pusher = FeishuPusher(self.config["feishu"])
        self.preference_learner = PreferenceLearner()

        self.fetchers = []
        self._init_fetchers()

    def _init_fetchers(self):
        sources = self.config.get("sources", {})

        if sources.get("hackernews", {}).get("enabled"):
            self.fetchers.append(HackerNewsFetcher(sources["hackernews"]))

        if sources.get("reddit", {}).get("enabled"):
            self.fetchers.append(RedditFetcher(sources["reddit"]))

        if sources.get("rss", {}).get("enabled"):
            self.fetchers.append(RSSFetcher(sources["rss"]))

    async def fetch_all(self):
        print(f"[{datetime.now()}] Starting fetch...")
        all_articles = []

        for fetcher in self.fetchers:
            try:
                articles = await fetcher.fetch()
                all_articles.extend(articles)
                print(f"  Fetched {len(articles)} from {fetcher.source_name}")
            except Exception as e:
                print(f"  Error fetching {fetcher.source_name}: {e}")

        # 计算分数
        for article in all_articles:
            article.score = calculate_score(article)

        # 去重
        unique_articles = deduplicate(all_articles)
        print(f"  After dedup: {len(unique_articles)} articles")

        # 存入数据库
        for article in unique_articles:
            self.db.insert_article(article)

        print(f"[{datetime.now()}] Fetch complete")

    async def push_news(self, period: str = "morning"):
        print(f"[{datetime.now()}] Starting {period} push...")

        # 获取未推送的文章
        content_config = self.config.get("content", {})
        max_articles = content_config.get("max_articles", 30)

        articles = self.db.get_unpushed_articles(limit=max_articles)

        if not articles:
            print("  No articles to push")
            return

        # AI 摘要
        articles = await self.summarizer.batch_summarize(articles)

        # 确定推送数量
        min_count = content_config.get("min_articles", 10)
        major_keywords = content_config.get("major_event_keywords", [])

        has_major_event = any(
            any(kw.lower() in a.title.lower() for kw in major_keywords)
            for a in articles
        )

        push_count = max_articles if has_major_event else min_count
        articles_to_push = articles[:push_count]

        # 推送
        success = await self.pusher.push(articles_to_push, period)

        if success:
            article_ids = [a.id for a in articles_to_push if a.id]
            self.db.mark_pushed(article_ids)
            print(f"  Pushed {len(articles_to_push)} articles")
        else:
            print("  Push failed")

    async def morning_push(self):
        await self.push_news("morning")

    async def evening_push(self):
        await self.push_news("evening")

    async def run_async(self):
        scheduler = NewsScheduler(self.config.get("schedule", {}))

        fetch_interval = self.config.get("schedule", {}).get("fetch_interval_hours", 2)
        scheduler.add_fetch_job(self.fetch_all, fetch_interval)
        scheduler.add_push_jobs(self.morning_push, self.evening_push)

        scheduler.start()

        print("AI News Agent started. Press Ctrl+C to exit.")

        # 启动时先执行一次抓取
        await self.fetch_all()

        # 保持运行
        try:
            while True:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            scheduler.shutdown()
            print("Agent stopped.")

def main():
    agent = AINewsAgent()
    try:
        asyncio.run(agent.run_async())
    except KeyboardInterrupt:
        print("Agent stopped.")

if __name__ == "__main__":
    main()
