from typing import Any


class ProviderManager:

    def __init__(
        self,
        primary_provider,
        fallback_providers: list[Any] | None = None
    ):
        self.primary_provider = primary_provider
        self.fallback_providers = fallback_providers or []

    async def generate(self, *args, **kwargs):

        providers = [
            self.primary_provider,
            *self.fallback_providers
        ]

        errors = []

        for provider in providers:

            try:
                return await provider.generate(*args, **kwargs)

            except Exception as error:
                errors.append({
                    "provider": provider.__class__.__name__,
                    "error": str(error)
                })

        raise RuntimeError(
            f"All LLM providers failed: {errors}"
        )