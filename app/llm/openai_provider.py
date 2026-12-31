from openai import AsyncOpenAI

from app.core.config import settings
from app.llm.provider import LLMProvider


class OpenAIProvider(LLMProvider):

    def __init__(self):
        self.model = settings.OPENAI_MODEL
        self.client = None

        if settings.OPENAI_API_KEY:
            self.client = AsyncOpenAI(
                api_key=settings.OPENAI_API_KEY
            )

    async def generate(
        self,
        messages,
        tools=None,
        response_format=None,
        model=None
    ):
        if self.client is None:
            raise RuntimeError(
                "OPENAI_API_KEY is not configured. "
                "Cannot generate a response."
            )

        response = await self.client.chat.completions.create(
            model=model or self.model,
            messages=messages,
            tools=tools or None,
            response_format=response_format
        )

        return response