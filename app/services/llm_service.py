import logging
from typing import List, AsyncIterator
from groq import AsyncGroq
from app.core.config import Settings
from app.core.exceptions import LLMError

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a helpful assistant that answers questions based strictly on the provided context.
If the answer cannot be found in the context, say so clearly. Do not make up information."""


class LLMService:
    """LLM answer generation via Groq API."""

    def __init__(self, settings: Settings):
        self._client = AsyncGroq(api_key=settings.groq_api_key)
        self._model = settings.llm_model

    def _build_prompt(self, question: str, context_chunks: List[str]) -> str:
        context = "\n\n---\n\n".join(context_chunks)
        return f"Context:\n{context}\n\nQuestion: {question}"

    async def generate_answer(self, question: str, context_chunks: List[str]) -> str:
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": self._build_prompt(question, context_chunks)},
                ],
                temperature=0.2,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise LLMError(str(e)) from e

    async def generate_answer_stream(
        self, question: str, context_chunks: List[str]
    ) -> AsyncIterator[str]:
        try:
            stream = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": self._build_prompt(question, context_chunks)},
                ],
                temperature=0.2,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except Exception as e:
            logger.error(f"LLM streaming failed: {e}")
            raise LLMError(str(e)) from e
