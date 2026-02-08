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
