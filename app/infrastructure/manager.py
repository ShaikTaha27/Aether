import time

from app.infrastructure.router import ModelRouter
from app.infrastructure.providers import ProviderManager
from app.infrastructure.monitor import InfrastructureMonitor
from app.infrastructure.rate_limiter import RateLimiter
from app.infrastructure.cost_tracker import CostTracker


class InfrastructureManager:

    def __init__(
        self,
        router: ModelRouter,
        provider_manager: ProviderManager,
        monitor: InfrastructureMonitor,
        rate_limiter: RateLimiter,
        cost_tracker: CostTracker
    ):
        self.router = router
        self.provider_manager = provider_manager
        self.monitor = monitor
        self.rate_limiter = rate_limiter
        self.cost_tracker = cost_tracker

    async def generate(
        self,
        messages,
        task_type="general",
        tools=None,
        response_format=None
    ):

        model = self.router.route(task_type)

        start_time = time.monotonic()

        try:
            async with self.rate_limiter.limit():

                response = await self.provider_manager.generate(
                    messages=messages,
                    tools=tools,
                    response_format=response_format,
                    model=model.model_id
                )

            duration = time.monotonic() - start_time

            usage = response.usage

            input_tokens = usage.prompt_tokens if usage else 0
            output_tokens = usage.completion_tokens if usage else 0

            self.monitor.record(
                provider=model.provider,
                model=model.name,
                status="success",
                duration=duration,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )

            self.cost_tracker.record(
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )

            return response

        except Exception:
            self.monitor.record(
                provider=model.provider,
                model=model.name,
                status="failed",
                duration=time.monotonic() - start_time
            )

            raise