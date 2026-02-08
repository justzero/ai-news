# AI News Collector 设计文档

## 概述

一个自动收集 AI 相关资讯并通过飞书机器人推送的 Agent，支持热度排序和个性化偏好学习。

## 需求摘要

| 项目 | 决策 |
|------|------|
| 信息来源 | HN、Reddit、TechCrunch、Twitter、机器之心、量子位、36氪 |
| 输出形式 | 飞书机器人卡片消息 |
| 推送频率 | 每天 2 次（早 8:00、晚 20:00） |
| 内容筛选 | 热度优先 → 逐步偏好学习 |
| 反馈方式 | 收藏按钮 |
| 内容量 | 动态调整（10-30 条） |
| 卡片格式 | 标题 + AI 中文摘要 + 热度 + 来源 + 链接 |
| 技术栈 | Python + SQLite + Docker |
| 部署 | VPS + Docker Compose |

## 系统架构

核心模块：
- Fetchers: 各数据源的采集器，支持插件式扩展
- Processor: 去重、AI 摘要生成、热度计算、排序
- Pusher: 飞书机器人消息推送
- Storage: SQLite 存储，轻量无需额外服务
- Scheduler: APScheduler 定时任务（早 8:00，晚 20:00）
- Preference Learner: 基于收藏行为学习用户偏好

## 数据源与采集策略

### 英文综合来源
- Hacker News: 官方 API, 热度=points+comments
- Reddit: Reddit API, 热度=upvotes+comments
- TechCrunch AI: RSS+爬虫
- The Verge AI: RSS
- OpenAI/Anthropic/Google 博客: RSS

### 社交媒体
- Twitter/X: Nitter 镜像或 RapidAPI

### 中文来源
- 机器之心: RSS+爬虫
- 量子位: 微信公众号 API/爬虫
- 36氪 AI 频道: RSS/爬虫

采集频率: 每 2 小时一次

## 内容处理

流程: 原始文章 -> 去重 -> AI摘要 -> 热度评分 -> 排序筛选 -> 推送

热度评分: score = log(1+likes)*0.4 + log(1+comments)*0.4 + recency*0.2

动态内容量: 平时10-15条，重大新闻20-30条

## 偏好学习

渐进式策略:
- 冷启动(0-30收藏): 纯热度排序
- 初步学习(30-100): 热度70% + 偏好30%
- 成熟期(100+): 热度30% + 偏好70%

## 项目结构

ai-news/
├── src/
│   ├── fetchers/       # 数据采集器
│   ├── processor/      # 内容处理
│   ├── pusher/         # 飞书推送
│   ├── preference/     # 偏好学习
│   ├── storage/        # 数据存储
│   ├── scheduler.py
│   └── main.py
├── config/
├── data/
├── Dockerfile
├── docker-compose.yml
└── requirements.txt

## 部署

docker-compose up -d
