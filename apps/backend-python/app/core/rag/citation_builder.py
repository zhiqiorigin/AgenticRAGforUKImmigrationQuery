from app.core.retrieval.service import RetrievalResult
from app.schemas.citation import Citation


class CitationBuilder:
    def build(self, results: list[RetrievalResult]) -> list[Citation]:
        return [
            Citation(
                source_id=result.chunk_id,
                title=result.title,
                url=result.url,
                category=result.category,
                topic_name=result.topic_name,
                topic_slug=result.topic_slug,
                category_path=result.category_path,
                section_path=result.section_path,
                section_title=result.section_title,
                # Keep enough of a GOV.UK section for decisive conditions near
                # the end of list-heavy chunks. Prompt construction applies its
                # own tighter focus/truncation after evidence selection.
                snippet=result.content[:1200],
                score=result.score,
            )
            for result in results
        ]
