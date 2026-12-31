from pathlib import Path

from qdrant_client import QdrantClient, models

from app.Knowledge.models import KnowledgeChunk


class KnowledgeVectorStore:

    COLLECTION_NAME = "aether_knowledge"

    def __init__(
        self,
        storage_path: str = "data/qdrant",
        vector_size: int = 1536
    ):

        Path(storage_path).mkdir(
            parents=True,
            exist_ok=True
        )

        self.client = QdrantClient(
            path=storage_path
        )

        self.vector_size = vector_size

        self._initialize_collection()

    def _initialize_collection(self):

        if self.client.collection_exists(
            self.COLLECTION_NAME
        ):
            return

        self.client.create_collection(
            collection_name=self.COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=self.vector_size,
                distance=models.Distance.COSINE
            )
        )

    def upsert(
        self,
        embedded_chunks: list[
            tuple[KnowledgeChunk, list[float]]
        ]
    ):

        if not embedded_chunks:
            return

        points = []

        for chunk, vector in embedded_chunks:

            if len(vector) != self.vector_size:
                raise ValueError(
                    f"Expected {self.vector_size} dimensions, "
                    f"received {len(vector)}"
                )

            points.append(
                models.PointStruct(
                    id=chunk.id,
                    vector=vector,
                    payload={
                        "document_id": chunk.document_id,
                        "chunk_id": chunk.id,
                        "chunk_index": chunk.chunk_index,
                        "content": chunk.content,
                        "metadata": chunk.metadata
                    }
                )
            )

        self.client.upsert(
            collection_name=self.COLLECTION_NAME,
            points=points,
            wait=True
        )

    def search(
        self,
        query_vector: list[float],
        limit: int = 5
    ):

        if len(query_vector) != self.vector_size:
            raise ValueError("Invalid query vector dimensions")

        results = self.client.query_points(
            collection_name=self.COLLECTION_NAME,
            query=query_vector,
            limit=limit,
            with_payload=True
        )

        return results.points

    def delete_document(self, document_id: str):

        self.client.delete(
            collection_name=self.COLLECTION_NAME,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(
                                value=document_id
                            )
                        )
                    ]
                )
            ),
            wait=True
        )

    def close(self):

        self.client.close()