from dataclasses import dataclass


@dataclass
class ModelConfig:

    name: str
    provider: str
    model_id: str
    context_window: int
    input_cost_per_1k: float
    output_cost_per_1k: float


class ModelRegistry:

    def __init__(self):
        self.models: dict[str, ModelConfig] = {}

    def register(self, config: ModelConfig):

        if config.name in self.models:
            raise ValueError(
                f"Model already registered: {config.name}"
            )

        self.models[config.name] = config

    def get(self, name: str) -> ModelConfig | None:
        return self.models.get(name)

    def list_models(self) -> list[ModelConfig]:
        return list(self.models.values())

    def remove(self, name: str) -> bool:

        if name not in self.models:
            return False

        del self.models[name]
        return True