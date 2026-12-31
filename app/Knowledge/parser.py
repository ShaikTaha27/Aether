from pathlib import Path
from docx import Document as WordDocument
from pypdf import PdfReader

from app.Knowledge.models import Document

class DocumentParser:

    def parse(self, document: Document) -> str:

        file_path = Path(document.source)

        if not file_path.is_file():
            raise FileNotFoundError(
                f"Stored document not found: {file_path}"
            )

        if document.content_type == "application/pdf":
            content = self._parse_pdf(file_path)

        elif document.content_type == (
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"

        ):
            content = self._parse_docx(file_path)

        elif document.content_type in(
            "text/plain",
            "text/markdown"
        ):

            content = self._parse_text(file_path)


        else:
            raise ValueError(
                f"Unsupported content type: {document.content_type}"
            )

        content = content.strip()

        if not content:
            raise ValueError(
                f"No readable text found in {document.name}"
            )

        return content

    def _parse_pdf(self, file_path: Path) -> str:

        reader = PdfReader(file_path)

        pages = []

        for page in reader.pages:

            text = page.extract_text() or ""

            if text.strip():
                pages.append(text)

        return "\n\n".join(pages)

    def _parse_docx(self, file_path: Path) -> str:

        document = WordDocument(file_path)

        sections = []

        for paragraph in document.paragraphs:

            if paragraph.text.strip():
                sections.append(paragraph.text)

        for table in document.tables:

            for row in table.rows:

                cells = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                sections.append("|".join(cells))


        return "\n\n".join(sections)

    def _parse_text(self, file_path: Path) -> str:

        return file_path.read_text(
            encoding="utf-8-sig"
        )

    
