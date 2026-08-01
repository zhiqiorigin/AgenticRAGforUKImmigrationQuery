import re

from app.ingestion.govuk.schemas import GovUkRecord, NormalizedGovUkDocument


class GovUkNormalizer:
    def normalize(self, record: GovUkRecord) -> NormalizedGovUkDocument:
        return NormalizedGovUkDocument(
            title=self._clean_text(record.title),
            url=record.url,
            category=record.topic_slug or self._infer_category(record.url),
            subcategory=self._fit_column(record.category_name),
            page_type=record.type,
            content=self._clean_text(record.text),
            last_crawled_at=record.created_at,
            last_updated_at=record.updated_at,
            metadata={
                "source": "GOV.UK",
                "category_id": record.category_id,
                "category_name": record.category_name,
                "category_level": record.category_level,
                "parent_category_id": record.parent_category_id,
                "topic_id": record.topic_id,
                "topic_name": record.topic_name,
                "topic_slug": record.topic_slug,
                "category_path": record.category_path,
                "category_path_ids": record.category_path_ids,
                "text_length": record.text_length,
                "text_format": record.text_format or "markdown",
                "sections": record.sections,
            },
        )

    def _clean_text(self, value: str) -> str:
        value = value.replace("鈥檙e", "'re").replace("鈥檝e", "'ve").replace("鈥檒l", "'ll")
        value = value.replace("鈥榠", "i").replace("拢", "£")
        value = re.sub(r"[ \t]+", " ", value)
        value = re.sub(r"\n{3,}", "\n\n", value)
        return value.strip()

    def _fit_column(self, value: str | None, max_length: int = 150) -> str | None:
        if not value:
            return None
        cleaned = self._clean_text(value)
        if len(cleaned) <= max_length:
            return cleaned
        return cleaned[: max_length - 1].rstrip() + "…"

    def _infer_category(self, url: str) -> str | None:
        if "/student" in url or "student-visa" in url:
            return "student-visas"
        if "/work" in url or "worker" in url or "sponsor" in url:
            return "work-visas"
        if "family" in url or "partner" in url or "spouse" in url:
            return "family-visas"
        if "visitor" in url or "visit-" in url or "tourist" in url:
            return "tourist-short-stay-visas"
        if "settle" in url or "indefinite-leave" in url:
            return "settle-in-the-uk"
        if "asylum" in url:
            return "asylum"
        return None
