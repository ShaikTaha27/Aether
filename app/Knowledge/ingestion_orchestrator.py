from app.Knowledge.ingestion import DocumentIngestion
from app.Knowledge.parser import DocumentParser
from app.Knowledge.chunking import DocumentChunker
from app.Knowledge.storage import KnowledgeStore
from app.Knowledge.embedding_service import KnowledgeEmbeddingService
from app.Knowledge.vector_store import KnowledgeVectorStore
from app.Knowledge.graph_ingestion import KnowledgeGraphIngestion
from app.Knowledge.models import DocumentStatus


class KnowledgeIngestionOrchestrator:

    def __init__(
        self,
        ingestion: DocumentIngestion,
        parser: DocumentParser,
        chunker: DocumentChunker,
        store: KnowledgeStore,
        embedding_service: KnowledgeEmbeddingService,
        vector_store: KnowledgeVectorStore,
        graph_ingestion: KnowledgeGraphIngestion | None = None
    ):
        self.ingestion = ingestion
        self.parser = parser
        self.chunker = chunker
        self.store = store
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.graph_ingestion = graph_ingestion

    async def ingest(self, file_path: str) -> dict:

        document = self.ingestion.ingest(file_path)

        if document.status == DocumentStatus.COMPLETED:
            return {
                "document_id": document.id,
                "status": "completed",
                "message": "Document already ingested."
            }

        try:

            self.store.update_document_status(
                document.id,
                DocumentStatus.PROCESSING
            )

            # PARSE DOCUMENT
            content = self.parser.parse(document)

            # CHUNK DOCUMENT
            chunks = self.chunker.chunk(
                content=content,
                document_id=document.id
            )

            if not chunks:
                raise ValueError("Document produced no chunks.")

            # PERSIST CHUNKS
            self.store.save_chunks(chunks)

            # GENERATE EMBEDDINGS AND STORE VECTORS
            embedded_chunks = []

            if self.embedding_service.provider.client is not None:
                embedded_chunks = self.embedding_service.embed_chunks(chunks)
                self.vector_store.upsert(embedded_chunks)

            # KNOWLEDGE GRAPH
            graph_results = []

            if self.graph_ingestion:
                for chunk in chunks:
                    result = await self.graph_ingestion.process_chunk(chunk)
                    graph_results.append(result)

            # COMPLETE
            self.store.update_document_status(
                document.id,
                DocumentStatus.COMPLETED
            )

            return {
                "document_id": document.id,
                "document_name": document.name,
                "status": "completed",
                "chunks_created": len(chunks),
                "vectors_stored": len(embedded_chunks),
                "graph_results": graph_results
            }

        except Exception as error:

            self.store.update_document_status(
                document.id,
                DocumentStatus.FAILED,
                error=str(error)
            )

            raise