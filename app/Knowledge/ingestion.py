import hashlib
import shutil

from pathlib import Path

from app.Knowledge.models import Document, DocumentStatus
from app.Knowledge.storage import KnowledgeStore

class DocumentIngestion:

    SUPPORTED_TYPES = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocuments.wordprocessingml.document",
        ".txt": "text/plain",
        ".md": "text/markdown"
    }

    def __init__(
            self,
            store: KnowledgeStore,
            storage_path: str = "data/Knowledge"
    ):

            self.store = store
            self.storage_path = Path(storage_path)
            self.storage_path.mkdir(parents=True, exist_ok = True)

    def ingest(self, file_path: str) -> Document:

          source_path = Path(file_path)

          if not source_path.is_file():
                raise FileNotFoundError(file_path)

          content_type = self.SUPPORTED_TYPES.get(
                source_path.suffix.lower()
          )

          if content_type is None:
                raise ValueError("Unsupported document format")

          content_hash = self._caluclate_hash(source_path)

          existing = self.store.find_by_hash(content_hash)

          if existing:
                return existing

          document_id = Document(
                name=source_path.name,
                source="",
                content_type=content_type,
                content_hash=content_hash
          ).id

          destination = self.storage_path / document_id

          shutil.copy2(source_path, destination)

          document = Document(
                id=document_id,
                name=source_path.name,
                source=str(destination),
                content_type=content_type,
                content_hash=content_hash,
                status=DocumentStatus.PENDING
          )

          try:
                self.store.save_document(document)

          except Exception:
                destination.unlink(missing_ok=True)
                raise

          return document

    def _caluclate_hash(self, file_path: Path) -> str:

          digest = hashlib.sha256()

          with file_path.open("rb") as file:
                for block in iter(
                      lambda: file.read(1024 * 1024),
                      b""
                ):
                      digest.update(block)

          return digest.hexdigest()