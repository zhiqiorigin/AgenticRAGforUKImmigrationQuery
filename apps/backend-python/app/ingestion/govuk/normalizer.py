import re

from app.ingestion.govuk.schemas import GovUkRecord, NormalizedGovUkDocument


class GovUkNormalizer:
    def normalize(self, record: GovUkRecord) -> NormalizedGovUkDocument:
        return NormalizedGovUkDocument(
            title=self._clean_text(record.title),
            url=record.url,
            category=self._infer_category(record.url),
            page_type=record.type,
            content=self._clean_text(record.text),
            last_crawled_at=record.created_at,
            last_updated_at=record.updated_at,
            metadata={
                "source": "GOV.UK",
                "category_id": record.category_id,
                "text_length": record.text_length,
            },
        )

    def _clean_text(self, value: str) -> str:
        value = value.replace("鈥檙e", "'re").replace("鈥檝e", "'ve").replace("鈥檒l", "'ll")
        value = value.replace("鈥榠", "i").replace("拢", "£")
        value = re.sub(r"[ \t]+", " ", value)
        value = re.sub(r"\n{3,}", "\n\n", value)
        return value.strip()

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

