from app.infrastructure.models import ModelRegistry, ModelConfig


class ModelRouter:

    def __init__(self, registry: ModelRegistry):
        self.registry = registry

    def route(self, task_type: str) -> ModelConfig:

        routing_rules = {
            "simple": "fast",
            "reasoning": "advanced",
            "coding": "coding",
            "general": "default"
        }

        model_name = routing_rules.get(
            task_type.lower(),
            "default"
        )

        model = self.registry.get(model_name)

        # Fall back to the default model when
        # a specialized model is not registered.
        if model is None:
            model = self.registry.get("default")

        if model is None:
            raise ValueError(
                "No default model registered in ModelRegistry."
            )

        return model