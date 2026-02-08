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
