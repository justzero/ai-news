from typing import Optional
import anthropic

class Summarizer:
    def __init__(self, config: dict):
        self.provider = config.get("provider", "anthropic")
        self.api_key = config.get("api_key")
        self.model = config.get("model", "claude-haiku-4-5-20251001")
        self.base_url = config.get("base_url")  # 自定义 API 地址

        if self.provider == "anthropic":
            if self.base_url:
                self.client = anthropic.AsyncAnthropic(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
            else:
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
