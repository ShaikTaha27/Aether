import math


class VectorSearch:

    @staticmethod
    def cosine_similarity(
        vector_a: list[float],
        vector_b: list[float]
    ) -> float:

        if len(vector_a) != len(vector_b):
            raise ValueError(
                "Embedding dimensions must match."
            )

        if not vector_a:
            raise ValueError("Vector cannot be empty.")

        dot_product = sum(
            a * b
            for a, b in zip(vector_a, vector_b)
        )

        magnitude_a = math.sqrt(
            sum(a * a for a in vector_a)
        )

        magnitude_b = math.sqrt(
            sum(b * b for b in vector_b)
        )

        if magnitude_a == 0 or magnitude_b == 0:
            return 0.0

        return dot_product / (
            magnitude_a * magnitude_b
        )

    def rank(
            self,
            query_embedding: list[float],
            memory_embedding: list[tuple[str, list[float]]],
            limit: int = 10
    ) -> list[tuple[str, float]]:

        ranked = []

        for memory_id, embedding in memory_embedding:

            similarity = self.cosine_similarity(
                query_embedding,
                embedding
            )

            ranked.append((memory_id, similarity))

        ranked.sort(
            key=lambda item: item[1],
            reverse=True
        )

        return ranked[:limit]