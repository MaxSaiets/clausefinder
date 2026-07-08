"""
LLM Client wrapping OpenAI API with token/cost tracking.
"""
import structlog
from typing import List, Dict, Any, Tuple
from openai import OpenAI
from app.config import settings

logger = structlog.get_logger(__name__)

# Very rough pricing as of mid-2024 (USD per 1M tokens)
PRICING = {
    "text-embedding-3-small": {"in": 0.02, "out": 0.0},
    "gpt-4o-mini": {"in": 0.150, "out": 0.600},
    "gpt-4o": {"in": 5.0, "out": 15.0}
}

class CallRecord:
    def __init__(self, purpose: str, model: str, tokens_in: int, tokens_out: int, cost_usd: float):
        self.purpose = purpose
        self.model = model
        self.tokens_in = tokens_in
        self.tokens_out = tokens_out
        self.cost_usd = cost_usd

class LlmClient:
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.records: List[CallRecord] = []
        
    def _calculate_cost(self, model: str, tokens_in: int, tokens_out: int) -> float:
        rates = PRICING.get(model, {"in": 0.0, "out": 0.0})
        cost = (tokens_in / 1_000_000) * rates["in"] + (tokens_out / 1_000_000) * rates["out"]
        return cost

    def embed_texts(self, texts: List[str], purpose: str = "embed") -> List[List[float]]:
        """Fetch embeddings for a batch of texts."""
        if not texts:
            return []
            
        model = settings.embed_model
        response = self.client.embeddings.create(
            input=texts,
            model=model
        )
        
        embeddings = [data.embedding for data in response.data]
        
        tokens_in = response.usage.prompt_tokens
        cost = self._calculate_cost(model, tokens_in, 0)
        
        self.records.append(CallRecord(purpose, model, tokens_in, 0, cost))
        
        logger.info("llm_call", purpose=purpose, model=model, tokens=tokens_in, cost_usd=cost)
        return embeddings

    def chat(self, messages: List[Dict[str, str]], purpose: str, model: str = None, **kwargs) -> Tuple[str, Any]:
        """Execute a chat completion call."""
        model = model or settings.llm_model
        
        response = self.client.chat.completions.create(
            model=model,
            messages=messages,
            **kwargs
        )
        
        content = response.choices[0].message.content
        
        tokens_in = response.usage.prompt_tokens
        tokens_out = response.usage.completion_tokens
        cost = self._calculate_cost(model, tokens_in, tokens_out)
        
        self.records.append(CallRecord(purpose, model, tokens_in, tokens_out, cost))
        logger.info("llm_call", purpose=purpose, model=model, tokens_in=tokens_in, tokens_out=tokens_out, cost_usd=cost)
        
        return content, response

    def clear_records(self):
        self.records = []
