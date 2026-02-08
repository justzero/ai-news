# AI News Collector 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个自动收集 AI 资讯并通过飞书机器人推送的 Agent

**Architecture:** 采集器插件化架构，SQLite 存储，APScheduler 定时调度，飞书卡片消息推送，渐进式偏好学习

**Tech Stack:** Python 3.11+, httpx, feedparser, APScheduler, SQLite, anthropic SDK, Docker

---

## Phase 1: 项目骨架

### Task 1: 初始化项目结构

**Files:**
- Create: `src/__init__.py`
- Create: `src/fetchers/__init__.py`
- Create: `src/processor/__init__.py`
- Create: `src/pusher/__init__.py`
- Create: `src/preference/__init__.py`
- Create: `src/storage/__init__.py`
- Create: `config/config.example.yaml`
- Create: `requirements.txt`
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `.gitignore`

**Step 1: 创建目录结构**

```bash
mkdir -p src/{fetchers,processor,pusher,preference,storage}
mkdir -p config data tests
touch src/__init__.py
touch src/fetchers/__init__.py
touch src/processor/__init__.py
touch src/pusher/__init__.py
touch src/preference/__init__.py
touch src/storage/__init__.py
```

**Step 2: 创建 requirements.txt**

```
httpx>=0.27.0
feedparser>=6.0.10
apscheduler>=3.10.4
anthropic>=0.40.0
pyyaml>=6.0.1
python-dateutil>=2.8.2
```

**Step 3: 创建 config.example.yaml**

```yaml
feishu:
  webhook_url: "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_WEBHOOK"
  app_id: ""
  app_secret: ""

llm:
  provider: "anthropic"
  api_key: "YOUR_API_KEY"
  model: "claude-haiku-4-5-20251001"

schedule:
  morning: "08:00"
  evening: "20:00"
  timezone: "Asia/Shanghai"
  fetch_interval_hours: 2

content:
  min_articles: 10
  max_articles: 30
  major_event_keywords:
    - "GPT-5"
    - "Claude 4"
    - "Gemini 2"

sources:
  hackernews:
    enabled: true
    ai_keywords:
      - "AI"
      - "LLM"
      - "GPT"
      - "Claude"
      - "machine learning"
      - "neural"
  reddit:
    enabled: true
    subreddits:
      - "MachineLearning"
      - "artificial"
  rss:
    enabled: true
    feeds:
      - name: "机器之心"
        url: "https://www.jiqizhixin.com/rss"
        lang: "zh"
      - name: "量子位"
        url: "https://www.qbitai.com/feed"
        lang: "zh"
      - name: "TechCrunch AI"
        url: "https://techcrunch.com/category/artificial-intelligence/feed/"
        lang: "en"
      - name: "The Verge AI"
        url: "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"
        lang: "en"
      - name: "OpenAI Blog"
        url: "https://openai.com/blog/rss/"
        lang: "en"
```

**Step 4: 创建 .gitignore**

```
__pycache__/
*.py[cod]
.env
config/config.yaml
data/*.db
.venv/
venv/
*.egg-info/
dist/
build/
.pytest_cache/
```

**Step 5: 创建 Dockerfile**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY config/ ./config/

CMD ["python", "-m", "src.main"]
```

**Step 6: 创建 docker-compose.yml**

```yaml
services:
  ai-news:
    build: .
    volumes:
      - ./data:/app/data
      - ./config/config.yaml:/app/config/config.yaml:ro
    environment:
      - TZ=Asia/Shanghai
    restart: unless-stopped
```

**Step 7: 初始化 git 并提交**

```bash
git init
git add .
git commit -m "chore: initialize project structure"
```

---

### Task 2: 数据模型与存储层

**Files:**
- Create: `src/storage/models.py`
- Create: `src/storage/database.py`
- Create: `tests/test_storage.py`

**Step 1: 写失败测试 - 数据库初始化**

```python
# tests/test_storage.py
import os
import tempfile
import pytest
from src.storage.database import Database

def test_database_creates_tables():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        db = Database(db_path)
        
        # 验证表存在
        tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        table_names = [t[0] for t in tables]
        
        assert "articles" in table_names
        assert "favorites" in table_names
        assert "user_preferences" in table_names
        db.close()
```

**Step 2: 运行测试验证失败**

Run: `python -m pytest tests/test_storage.py -v`
Expected: FAIL - ModuleNotFoundError

**Step 3: 实现 models.py**

```python
# src/storage/models.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Article:
    id: Optional[int]
    source: str
    title: str
    url: str
    summary: Optional[str]
    ai_summary: Optional[str]
    likes: int
    comments: int
    score: float
    lang: str
    published_at: datetime
    fetched_at: datetime
    pushed: bool = False

@dataclass
class Favorite:
    id: Optional[int]
    user_id: str
    article_id: int
    created_at: datetime

@dataclass
class UserPreference:
    id: Optional[int]
    user_id: str
    source_weights: str  # JSON
    keyword_weights: str  # JSON
    updated_at: datetime
```

**Step 4: 实现 database.py**

```python
# src/storage/database.py
import sqlite3
from datetime import datetime
from typing import List, Optional
from .models import Article, Favorite

class Database:
    def __init__(self, db_path: str = "data/news.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
    
    def _create_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT UNIQUE NOT NULL,
                summary TEXT,
                ai_summary TEXT,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                score REAL DEFAULT 0,
                lang TEXT DEFAULT 'en',
                published_at TIMESTAMP,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                pushed INTEGER DEFAULT 0
            );
            
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                article_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (article_id) REFERENCES articles(id)
            );
            
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                source_weights TEXT DEFAULT '{}',
                keyword_weights TEXT DEFAULT '{}',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE INDEX IF NOT EXISTS idx_articles_source ON articles(source);
            CREATE INDEX IF NOT EXISTS idx_articles_pushed ON articles(pushed);
            CREATE INDEX IF NOT EXISTS idx_articles_score ON articles(score DESC);
        """)
        self.conn.commit()
    
    def execute(self, sql: str, params: tuple = ()):
        return self.conn.execute(sql, params)
    
    def insert_article(self, article: Article) -> Optional[int]:
        try:
            cursor = self.conn.execute("""
                INSERT OR IGNORE INTO articles 
                (source, title, url, summary, ai_summary, likes, comments, score, lang, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article.source, article.title, article.url, article.summary,
                article.ai_summary, article.likes, article.comments, 
                article.score, article.lang, article.published_at
            ))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None
    
    def get_unpushed_articles(self, limit: int = 30) -> List[Article]:
        rows = self.conn.execute("""
            SELECT * FROM articles 
            WHERE pushed = 0 
            ORDER BY score DESC 
            LIMIT ?
        """, (limit,)).fetchall()
        return [self._row_to_article(row) for row in rows]
    
    def mark_pushed(self, article_ids: List[int]):
        placeholders = ",".join("?" * len(article_ids))
        self.conn.execute(
            f"UPDATE articles SET pushed = 1 WHERE id IN ({placeholders})",
            article_ids
        )
        self.conn.commit()
    
    def add_favorite(self, user_id: str, article_id: int):
        self.conn.execute(
            "INSERT INTO favorites (user_id, article_id) VALUES (?, ?)",
            (user_id, article_id)
        )
        self.conn.commit()
    
    def get_user_favorites(self, user_id: str) -> List[int]:
        rows = self.conn.execute(
            "SELECT article_id FROM favorites WHERE user_id = ?",
            (user_id,)
        ).fetchall()
        return [row[0] for row in rows]
    
    def _row_to_article(self, row) -> Article:
        return Article(
            id=row["id"],
            source=row["source"],
            title=row["title"],
            url=row["url"],
            summary=row["summary"],
            ai_summary=row["ai_summary"],
            likes=row["likes"],
            comments=row["comments"],
            score=row["score"],
            lang=row["lang"],
            published_at=row["published_at"],
            fetched_at=row["fetched_at"],
            pushed=bool(row["pushed"])
        )
    
    def close(self):
        self.conn.close()
```

**Step 5: 运行测试验证通过**

Run: `python -m pytest tests/test_storage.py -v`
Expected: PASS

**Step 6: 提交**

```bash
git add src/storage/ tests/
git commit -m "feat: add database storage layer with Article model"
```

---

### Task 3: 配置加载器

**Files:**
- Create: `src/config.py`
- Create: `tests/test_config.py`

**Step 1: 写失败测试**

```python
# tests/test_config.py
import os
import tempfile
import pytest
from src.config import load_config

def test_load_config_from_yaml():
    yaml_content = """
feishu:
  webhook_url: "https://example.com/webhook"
llm:
  provider: "anthropic"
  api_key: "test-key"
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(yaml_content)
        f.flush()
        
        config = load_config(f.name)
        assert config["feishu"]["webhook_url"] == "https://example.com/webhook"
        assert config["llm"]["api_key"] == "test-key"
        
    os.unlink(f.name)
```

**Step 2: 运行测试验证失败**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL

**Step 3: 实现 config.py**

```python
# src/config.py
import os
import yaml
from typing import Dict, Any

def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 支持环境变量覆盖
    if os.environ.get("FEISHU_WEBHOOK_URL"):
        config["feishu"]["webhook_url"] = os.environ["FEISHU_WEBHOOK_URL"]
    if os.environ.get("LLM_API_KEY"):
        config["llm"]["api_key"] = os.environ["LLM_API_KEY"]
    
    return config

_config = None

def get_config() -> Dict[str, Any]:
    global _config
    if _config is None:
        _config = load_config()
    return _config
```

**Step 4: 运行测试**

Run: `python -m pytest tests/test_config.py -v`
Expected: PASS

**Step 5: 提交**

```bash
git add src/config.py tests/test_config.py
git commit -m "feat: add config loader with env override support"
```

---

## Phase 2: 数据采集器

### Task 4: 采集器基类

**Files:**
- Create: `src/fetchers/base.py`
- Create: `tests/test_fetchers.py`

**Step 1: 写测试**

```python
# tests/test_fetchers.py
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
```

**Step 2: 运行测试**

Run: `python -m pytest tests/test_fetchers.py -v`
Expected: FAIL

**Step 3: 实现 base.py**

```python
# src/fetchers/base.py
from abc import ABC, abstractmethod
from typing import List, Dict, Any
import httpx
from src.storage.models import Article

class BaseFetcher(ABC):
    source_name: str = "unknown"
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = httpx.AsyncClient(timeout=30.0)
    
    @abstractmethod
    async def fetch(self) -> List[Article]:
        pass
    
    async def close(self):
        await self.client.aclose()
```

**Step 4: 添加 pytest-asyncio 依赖并测试**

```bash
echo "pytest>=8.0.0" >> requirements.txt
echo "pytest-asyncio>=0.23.0" >> requirements.txt
pip install pytest pytest-asyncio
```

Run: `python -m pytest tests/test_fetchers.py -v`
Expected: PASS

**Step 5: 提交**

```bash
git add src/fetchers/base.py tests/test_fetchers.py requirements.txt
git commit -m "feat: add BaseFetcher abstract class"
```

---

### Task 5: Hacker News 采集器

**Files:**
- Create: `src/fetchers/hackernews.py`
- Modify: `tests/test_fetchers.py`

**Step 1: 添加测试**

```python
# 追加到 tests/test_fetchers.py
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
```

**Step 2: 实现 hackernews.py**

```python
# src/fetchers/hackernews.py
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
```

**Step 3: 运行测试**

Run: `python -m pytest tests/test_fetchers.py::test_hackernews_fetcher_parse -v`
Expected: PASS

**Step 4: 提交**

```bash
git add src/fetchers/hackernews.py tests/test_fetchers.py
git commit -m "feat: add Hacker News fetcher"
```

---

### Task 6: RSS 通用采集器

**Files:**
- Create: `src/fetchers/rss.py`
- Modify: `tests/test_fetchers.py`

**Step 1: 添加测试**

```python
# 追加到 tests/test_fetchers.py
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
```

**Step 2: 实现 rss.py**

```python
# src/fetchers/rss.py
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
```

**Step 3: 运行测试**

Run: `python -m pytest tests/test_fetchers.py::test_rss_parse_entry -v`
Expected: PASS

**Step 4: 提交**

```bash
git add src/fetchers/rss.py tests/test_fetchers.py
git commit -m "feat: add RSS fetcher for multiple feeds"
```

---

### Task 7: Reddit 采集器

**Files:**
- Create: `src/fetchers/reddit.py`
- Modify: `tests/test_fetchers.py`

**Step 1: 添加测试**

```python
# 追加到 tests/test_fetchers.py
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
```

**Step 2: 实现 reddit.py**

```python
# src/fetchers/reddit.py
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
```

**Step 3: 运行测试**

Run: `python -m pytest tests/test_fetchers.py::test_reddit_parse_post -v`
Expected: PASS

**Step 4: 提交**

```bash
git add src/fetchers/reddit.py tests/test_fetchers.py
git commit -m "feat: add Reddit fetcher"
```

---

## Phase 3: 内容处理

### Task 8: 热度评分器

**Files:**
- Create: `src/processor/scorer.py`
- Create: `tests/test_processor.py`

**Step 1: 写测试**

```python
# tests/test_processor.py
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
```

**Step 2: 运行测试**

Run: `python -m pytest tests/test_processor.py -v`
Expected: FAIL

**Step 3: 实现 scorer.py**

```python
# src/processor/scorer.py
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
```

**Step 4: 运行测试**

Run: `python -m pytest tests/test_processor.py -v`
Expected: PASS

**Step 5: 提交**

```bash
git add src/processor/scorer.py tests/test_processor.py
git commit -m "feat: add hot score calculator with recency decay"
```

---

### Task 9: 去重器

**Files:**
- Create: `src/processor/dedup.py`
- Modify: `tests/test_processor.py`

**Step 1: 添加测试**

```python
# 追加到 tests/test_processor.py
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
```

**Step 2: 实现 dedup.py**

```python
# src/processor/dedup.py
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
```

**Step 3: 运行测试**

Run: `python -m pytest tests/test_processor.py -v`
Expected: PASS

**Step 4: 提交**

```bash
git add src/processor/dedup.py tests/test_processor.py
git commit -m "feat: add deduplication by URL and title similarity"
```

---

### Task 10: AI 摘要生成器

**Files:**
- Create: `src/processor/summarizer.py`
- Modify: `tests/test_processor.py`

**Step 1: 添加测试 (mock)**

```python
# 追加到 tests/test_processor.py
from unittest.mock import AsyncMock, patch
from src.processor.summarizer import Summarizer

@pytest.mark.asyncio
async def test_summarizer_generates_chinese_summary():
    mock_response = AsyncMock()
    mock_response.content = [AsyncMock(text="这是一篇关于 AI 的文章摘要")]
    
    with patch('anthropic.AsyncAnthropic') as mock_client:
        mock_client.return_value.messages.create = AsyncMock(return_value=mock_response)
        
        summarizer = Summarizer({"provider": "anthropic", "api_key": "test", "model": "claude-haiku-4-5-20251001"})
        summary = await summarizer.summarize("This is an article about AI advancements.", "en")
        
        assert summary is not None
        assert len(summary) > 0
```

**Step 2: 实现 summarizer.py**

```python
# src/processor/summarizer.py
from typing import Optional
import anthropic

class Summarizer:
    def __init__(self, config: dict):
        self.provider = config.get("provider", "anthropic")
        self.api_key = config.get("api_key")
        self.model = config.get("model", "claude-haiku-4-5-20251001")
        
        if self.provider == "anthropic":
            self.client = anthropic.AsyncAnthropic(api_key=self.api_key)
    
    async def summarize(self, content: str, lang: str = "en") -> Optional[str]:
        if not content or len(content) < 50:
            return None
        
        prompt = self._build_prompt(content, lang)
        
        try:
            if self.provider == "anthropic":
                response = await self.client.messages.create(
                    model=self.model,
                    max_tokens=200,
                    messages=[{"role": "user", "content": prompt}]
                )
                return response.content[0].text.strip()
        except Exception as e:
            print(f"Summarization error: {e}")
            return None
    
    def _build_prompt(self, content: str, lang: str) -> str:
        if lang == "zh":
            return f"请用1-2句话概括以下内容的要点（中文，不超过100字）:\n\n{content[:1500]}"
        else:
            return f"请用1-2句中文概括以下英文内容的要点（不超过100字）:\n\n{content[:1500]}"
    
    async def batch_summarize(self, articles: list) -> list:
        for article in articles:
            if article.summary and not article.ai_summary:
                article.ai_summary = await self.summarize(
                    article.summary, 
                    article.lang
                )
        return articles
```

**Step 3: 运行测试**

Run: `python -m pytest tests/test_processor.py::test_summarizer_generates_chinese_summary -v`
Expected: PASS

**Step 4: 提交**

```bash
git add src/processor/summarizer.py tests/test_processor.py
git commit -m "feat: add AI summarizer with Claude API"
```

---

## Phase 4: 飞书推送

### Task 11: 飞书机器人推送

**Files:**
- Create: `src/pusher/feishu.py`
- Create: `tests/test_pusher.py`

**Step 1: 写测试**

```python
# tests/test_pusher.py
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch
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
    with patch('httpx.AsyncClient.post') as mock_post:
        mock_post.return_value = AsyncMock(status_code=200, json=lambda: {"code": 0})
        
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
```

**Step 2: 实现 feishu.py**

```python
# src/pusher/feishu.py
from datetime import datetime
from typing import List
import httpx
from src.storage.models import Article

class FeishuPusher:
    def __init__(self, config: dict):
        self.webhook_url = config.get("webhook_url")
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def push(self, articles: List[Article], period: str = "morning") -> bool:
        if not articles:
            return True
        
        card = self._build_card(articles, period)
        
        try:
            resp = await self.client.post(self.webhook_url, json=card)
            result = resp.json()
            return result.get("code") == 0
        except Exception as e:
            print(f"Push error: {e}")
            return False
    
    def _build_card(self, articles: List[Article], period: str) -> dict:
        title = "🔥 AI 日报 - 早间版" if period == "morning" else "🔥 AI 日报 - 晚间版"
        date_str = datetime.now().strftime("%Y.%m.%d")
        
        elements = []
        
        for i, article in enumerate(articles[:20], 1):
            summary = article.ai_summary or article.summary or ""
            if len(summary) > 100:
                summary = summary[:100] + "..."
            
            hot_display = self._format_hot(article.likes)
            
            elements.append({
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"**{i}. {article.title}**\n{summary}\n🔥 热度: {hot_display} | 📰 {article.source}"
                }
            })
            
            elements.append({
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "🔗 阅读原文"},
                        "type": "primary",
                        "url": article.url
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "⭐ 收藏"},
                        "type": "default",
                        "value": {"article_id": article.id}
                    }
                ]
            })
            
            elements.append({"tag": "hr"})
        
        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "subtitle": {"tag": "plain_text", "content": date_str},
                    "template": "blue"
                },
                "elements": elements
            }
        }
    
    def _format_hot(self, likes: int) -> str:
        if likes >= 1000:
            return f"{likes / 1000:.1f}k"
        return str(likes)
    
    async def close(self):
        await self.client.aclose()
```

**Step 3: 运行测试**

Run: `python -m pytest tests/test_pusher.py -v`
Expected: PASS

**Step 4: 提交**

```bash
git add src/pusher/feishu.py tests/test_pusher.py
git commit -m "feat: add Feishu bot pusher with card message"
```

---

## Phase 5: 偏好学习

### Task 12: 偏好学习器

**Files:**
- Create: `src/preference/learner.py`
- Create: `tests/test_preference.py`

**Step 1: 写测试**

```python
# tests/test_preference.py
import pytest
import json
from src.preference.learner import PreferenceLearner

def test_update_preference_from_favorites():
    learner = PreferenceLearner()
    
    # 模拟收藏数据
    favorites = [
        {"source": "Hacker News", "keywords": ["LLM", "Agent"]},
        {"source": "Hacker News", "keywords": ["GPT", "Agent"]},
        {"source": "机器之心", "keywords": ["大模型"]},
    ]
    
    preference = learner.calculate_preference(favorites)
    
    assert preference["sources"]["Hacker News"] > preference["sources"]["机器之心"]
    assert preference["keywords"]["Agent"] > preference["keywords"]["LLM"]

def test_get_preference_weight():
    learner = PreferenceLearner()
    
    # 冷启动阶段
    assert learner.get_preference_weight(10) == 0.0
    
    # 初步学习阶段
    assert learner.get_preference_weight(50) == 0.3
    
    # 成熟阶段
    assert learner.get_preference_weight(150) == 0.7
```

**Step 2: 实现 learner.py**

```python
# src/preference/learner.py
import json
from collections import defaultdict
from typing import Dict, List, Any

class PreferenceLearner:
    def __init__(self):
        self.min_favorites_for_learning = 30
        self.mature_threshold = 100
    
    def get_preference_weight(self, favorite_count: int) -> float:
        if favorite_count < self.min_favorites_for_learning:
            return 0.0  # 冷启动，纯热度
        elif favorite_count < self.mature_threshold:
            return 0.3  # 初步学习
        else:
            return 0.7  # 成熟期
    
    def calculate_preference(self, favorites: List[Dict]) -> Dict[str, Dict[str, float]]:
        source_counts = defaultdict(int)
        keyword_counts = defaultdict(int)
        
        for fav in favorites:
            source_counts[fav["source"]] += 1
            for kw in fav.get("keywords", []):
                keyword_counts[kw] += 1
        
        total = len(favorites) or 1
        
        source_weights = {
            source: count / total
            for source, count in source_counts.items()
        }
        
        max_kw_count = max(keyword_counts.values()) if keyword_counts else 1
        keyword_weights = {
            kw: count / max_kw_count
            for kw, count in keyword_counts.items()
        }
        
        return {
            "sources": source_weights,
            "keywords": keyword_weights
        }
    
    def calculate_preference_score(
        self, 
        article_source: str,
        article_keywords: List[str],
        preference: Dict[str, Dict[str, float]]
    ) -> float:
        source_score = preference.get("sources", {}).get(article_source, 0.5)
        
        keyword_scores = [
            preference.get("keywords", {}).get(kw, 0)
            for kw in article_keywords
        ]
        keyword_score = max(keyword_scores) if keyword_scores else 0
        
        return source_score * 0.4 + keyword_score * 0.6
    
    def blend_scores(
        self,
        hot_score: float,
        preference_score: float,
        favorite_count: int
    ) -> float:
        weight = self.get_preference_weight(favorite_count)
        return hot_score * (1 - weight) + preference_score * weight
```

**Step 3: 运行测试**

Run: `python -m pytest tests/test_preference.py -v`
Expected: PASS

**Step 4: 提交**

```bash
git add src/preference/learner.py tests/test_preference.py
git commit -m "feat: add preference learner with gradual weight adjustment"
```

---

## Phase 6: 调度与主入口

### Task 13: 主流程编排

**Files:**
- Create: `src/main.py`
- Create: `src/scheduler.py`

**Step 1: 实现 scheduler.py**

```python
# src/scheduler.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

class NewsScheduler:
    def __init__(self, config: dict):
        self.scheduler = AsyncIOScheduler()
        self.config = config
        self.timezone = config.get("timezone", "Asia/Shanghai")
    
    def add_push_jobs(self, morning_job, evening_job):
        morning_time = self.config.get("morning", "08:00")
        evening_time = self.config.get("evening", "20:00")
        
        morning_hour, morning_minute = map(int, morning_time.split(":"))
        evening_hour, evening_minute = map(int, evening_time.split(":"))
        
        self.scheduler.add_job(
            morning_job,
            CronTrigger(hour=morning_hour, minute=morning_minute, timezone=self.timezone),
            id="morning_push",
            name="Morning AI News Push"
        )
        
        self.scheduler.add_job(
            evening_job,
            CronTrigger(hour=evening_hour, minute=evening_minute, timezone=self.timezone),
            id="evening_push",
            name="Evening AI News Push"
        )
    
    def add_fetch_job(self, fetch_job, interval_hours: int = 2):
        self.scheduler.add_job(
            fetch_job,
            'interval',
            hours=interval_hours,
            id="fetch_news",
            name="Fetch AI News"
        )
    
    def start(self):
        self.scheduler.start()
    
    def shutdown(self):
        self.scheduler.shutdown()
```

**Step 2: 实现 main.py**

```python
# src/main.py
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
    
    def run(self):
        scheduler = NewsScheduler(self.config.get("schedule", {}))
        
        fetch_interval = self.config.get("schedule", {}).get("fetch_interval_hours", 2)
        scheduler.add_fetch_job(self.fetch_all, fetch_interval)
        scheduler.add_push_jobs(self.morning_push, self.evening_push)
        
        scheduler.start()
        
        print("AI News Agent started. Press Ctrl+C to exit.")
        
        # 启动时先执行一次抓取
        asyncio.get_event_loop().run_until_complete(self.fetch_all())
        
        try:
            asyncio.get_event_loop().run_forever()
        except KeyboardInterrupt:
            scheduler.shutdown()
            print("Agent stopped.")

def main():
    agent = AINewsAgent()
    agent.run()

if __name__ == "__main__":
    main()
```

**Step 3: 本地测试运行**

```bash
cp config/config.example.yaml config/config.yaml
# 编辑 config.yaml 填入真实的 webhook 和 API key
python -m src.main
```

**Step 4: 提交**

```bash
git add src/main.py src/scheduler.py
git commit -m "feat: add main agent with scheduler"
```

---

### Task 14: 完善 Docker 部署

**Files:**
- Modify: `Dockerfile`
- Modify: `docker-compose.yml`
- Create: `scripts/start.sh`

**Step 1: 更新 Dockerfile**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY src/ ./src/

# 创建数据目录
RUN mkdir -p /app/data

# 启动命令
CMD ["python", "-m", "src.main"]
```

**Step 2: 更新 docker-compose.yml**

```yaml
services:
  ai-news:
    build: .
    container_name: ai-news-agent
    volumes:
      - ./data:/app/data
      - ./config/config.yaml:/app/config/config.yaml:ro
    environment:
      - TZ=Asia/Shanghai
      - PYTHONUNBUFFERED=1
    restart: unless-stopped
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

**Step 3: 创建部署脚本**

```bash
# scripts/start.sh
#!/bin/bash
set -e

echo "Building and starting AI News Agent..."

docker-compose down || true
docker-compose build
docker-compose up -d

echo "Agent started. Check logs with: docker-compose logs -f"
```

**Step 4: 提交**

```bash
chmod +x scripts/start.sh
git add Dockerfile docker-compose.yml scripts/
git commit -m "feat: finalize Docker deployment setup"
```

---

## 部署检查清单

- [ ] 复制 `config/config.example.yaml` 为 `config/config.yaml`
- [ ] 填写飞书 Webhook URL
- [ ] 填写 Claude/OpenAI API Key
- [ ] 调整推送时间（如需要）
- [ ] 运行 `./scripts/start.sh`
- [ ] 检查 `docker-compose logs -f` 确认运行正常
