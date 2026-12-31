import re

from dataclasses import dataclass
from app.Knowledge.grounded_generation import GroundedAnswer

@dataclass
class Citation:
    document_id: str
    chunk_id: str
    valid: bool

@dataclass
class CitationReport:
    citations: list[Citation]
    valid_citation: list[Citation]
    invalid_citations: list[Citation]
    uncited_source: list[dict]

    @property
    def is_valid(self) -> bool:
        return len(self.invalid_citations) == 0


class CitationManager:

    CITATION_PATTERN = re.compile(
        r"\[Source:\s*([^|\]]+?)\s*\|\s*Chunk:\s*([^\]]+?)\s*\]"
    )

    def validate(
            self,
            answer: GroundedAnswer
    ) -> CitationReport:

        availabel_sources = {
            (
                source["document_id"],
                source["chunk_id"]
            )
            for source in answer.sources
        }

        matches = self.CITATION_PATTERN.findall(
            answer.answer
        )

        citations = []
        valid_citations = []
        invalid_citations = []

        cited_sources = set()

        for document_id, chunk_id in matches:

            document_id = document_id.strip()
            chunk_id = chunk_id.strip()

            source_key = (document_id, chunk_id)

            citation = Citation(
                document_id = document_id,
                chunk_id = chunk_id,
                valid = source_key in availabel_sources
            )

            citations.append(citation)
            cited_sources.add(source_key)

            if citation.valid:
                valid_citations.append(citation)
            else:
                invalid_citations.append(citation)


        uncited_sources = [
            source
            for source in answer.sources
            if (
                source["document_id"],
                source["chunk_Id"]
            ) not in cited_sources
        ]

        return CitationReport(
            citations=citations,
            valid_citations=valid_citations,
            invalid_citatations=invalid_citations,
            uncited_sources=uncited_sources
        )