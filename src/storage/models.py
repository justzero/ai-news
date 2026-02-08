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
