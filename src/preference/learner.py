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
