from app.Knowledge.models import KnowledgeChunk

class DocumentChunker:

    def __init__(
            self,
            chunk_size: int = 500,
            overlap: int = 100
    ):

        if chunk_size <= 0:
            raise ValueError("Chunk size must be positive")

        if overlap < 0 or overlap >= chunk_size:
            raise ValueError(
                "Overlap must be non-negetive and  smaller than chunk size"
            )

        self.chunk_size = chunk_size
        self.overlap = overlap


    def chunk(
        self,
        content: str,
        document_id: str,
    ) -> list[KnowledgeChunk]:

        words = content.split()

        if not words:
            return []

        chunks = []

        start = 0
        chunk_index = 0

        while start < len(words):

            end = min(
                start + self.chunk_size,
                len(words)
            )

            chunk_content = " ".join(words[start:end])

            chunks.append(
                KnowledgeChunk(
                    document_id=document_id,
                    content=chunk_content,
                    chunk_index=chunk_index,
                    metadata={
                        "start_word": start,
                        "end_word": end
                    }
                )
            )

            chunks_index += 1

            if end == len(words):
                break

            start = end - self.overlap

        return chunks